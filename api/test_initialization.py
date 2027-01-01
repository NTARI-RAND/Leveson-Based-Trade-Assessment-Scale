#!/usr/bin/env python3
"""Integration checks for SQLite initialization and API lifecycle.

Copyright (C) 2024 Network Theory Applied Research Institute
Licensed under GNU Affero General Public License v3.0 or later.
"""

import asyncio
import json
import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

_TEMP = tempfile.TemporaryDirectory()
os.environ['LBTAS_DB_PATH'] = str(Path(_TEMP.name) / 'api.sqlite')
os.environ['LBTAS_API_KEY'] = 'test-key'
os.environ['LBTAS_SUBMIT_KEY'] = 'test-key'

from api import event_store, main  # noqa: E402

if event_store.DEFAULT_DB_PATH != os.environ['LBTAS_DB_PATH']:
    raise RuntimeError('Event store was imported before the test database was configured')


async def request(method, path, body=None):
    """Send an ASGI HTTP request through the real application router."""
    sent = []
    payload = json.dumps(body).encode() if body is not None else b''
    received = False

    async def receive():
        nonlocal received
        if not received:
            received = True
            return {'type': 'http.request', 'body': payload, 'more_body': False}
        return {'type': 'http.disconnect'}

    async def send(message):
        sent.append(message)

    scope = {
        'type': 'http', 'asgi': {'version': '3.0'}, 'http_version': '1.1',
        'method': method, 'scheme': 'http', 'path': path, 'raw_path': path.encode(),
        'query_string': b'', 'root_path': '', 'server': ('test', 80),
        'client': ('test', 1234), 'headers': [(b'content-type', b'application/json'),
                                              (b'x-api-key', b'test-key')],
    }
    await main.app(scope, receive, send)
    status = next(message['status'] for message in sent if message['type'] == 'http.response.start')
    data = b''.join(message.get('body', b'') for message in sent if message['type'] == 'http.response.body')
    return status, json.loads(data)


class InitializationTests(unittest.TestCase):
    def test_api_startup_initializes_schema_and_requests_do_not_run_ddl(self):
        """Startup creates the schema; POST ratings and GET history run no DDL."""
        statements = []
        connect = sqlite3.connect

        def traced_connect(*args, **kwargs):
            conn = connect(*args, **kwargs)
            conn.set_trace_callback(statements.append)
            return conn

        async def exercise():
            with patch.object(event_store.sqlite3, 'connect', side_effect=traced_connect):
                async with main.app.router.lifespan_context(main.app):
                    self.assertTrue(any(s.lstrip().upper().startswith('CREATE TABLE') for s in statements))
                    statements.clear()
                    status, _ = await request('POST', '/ratings', {
                        'exchange_id': 'exchange-1', 'rater': 'alice', 'rated_party': 'bob',
                        'role': 'seller', 'value': 2,
                    })
                    self.assertEqual(status, 201)
                    status, data = await request('GET', '/ratings/bob/seller')
                    self.assertEqual(status, 200)
                    self.assertEqual(data['total'], 1)
                    self.assertFalse(any(s.lstrip().upper().startswith(('CREATE TABLE', 'CREATE INDEX'))
                                         for s in statements), statements)
                async with main.app.router.lifespan_context(main.app):
                    status, data = await request('GET', '/ratings/bob/seller')
                    self.assertEqual(status, 200)
                    self.assertEqual(data['total'], 1)

        asyncio.run(exercise())

    def test_standalone_connections_initialize_independent_databases(self):
        """Dropping implicit initialization breaks existing standalone callers."""
        with tempfile.TemporaryDirectory() as directory:
            for path in (':memory:', str(Path(directory) / 'new.sqlite')):
                conn = event_store.get_connection(path)
                event_store.insert_event(conn, 'e', 'alice', 'bob', 'seller', None, 2, None, '2026-01-01')
                self.assertEqual(len(event_store.get_events_for_party_role(conn, 'bob', 'seller')), 1)
                conn.close()

    def test_concurrent_connections_preserve_writes(self):
        """Independent concurrent database connections must retain each event."""
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / 'concurrent.sqlite')
            event_store.get_connection(path).close()

            def write(index):
                conn = event_store.get_connection(path, initialize=False)
                try:
                    event_store.get_events_for_party_role(conn, 'bob', 'seller')
                    event_store.insert_event(conn, f'e-{index}', 'alice', 'bob', 'seller', None, 2, None, '2026-01-01')
                    rows = event_store.get_events_for_party_role(conn, 'bob', 'seller')
                    self.assertIn(f'e-{index}', [row['exchange_id'] for row in rows])
                finally:
                    conn.close()

            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(write, range(12)))
            conn = event_store.get_connection(path)
            try:
                self.assertEqual(len(event_store.get_events_for_party_role(conn, 'bob', 'seller')), 12)
            finally:
                conn.close()

    def test_file_store_allows_writes_during_a_history_snapshot(self):
        """The initialized file store lets a writer commit while a reader holds a snapshot."""
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / 'concurrent-history.sqlite')
            event_store.initialize_database(path)
            with closing(event_store.get_connection(path, initialize=False)) as reader, \
                 closing(event_store.get_connection(path, initialize=False)) as writer:
                writer.execute('PRAGMA busy_timeout=100')
                reader.execute('BEGIN')
                self.assertEqual(event_store.get_events_for_party_role(reader, 'bob', 'seller'), [])
                event_store.insert_event(writer, 'while-reading', 'alice', 'bob', 'seller',
                                         None, 2, None, '2026-01-01')
                self.assertEqual(event_store.get_events_for_party_role(reader, 'bob', 'seller'), [])
                reader.rollback()
                self.assertEqual(len(event_store.get_events_for_party_role(reader, 'bob', 'seller')), 1)


class RatingWindowTests(unittest.IsolatedAsyncioTestCase):
    async def register(self, exchange_id, **window):
        return await request('POST', '/exchanges', {
            'exchange_id': exchange_id, 'party_a': 'alice', 'role_a': 'buyer',
            'party_b': 'bob', 'role_b': 'seller', **window,
        })


    async def test_rating_window_rejects_coerced_values(self):
        """Only a JSON integer can set a custom rating window."""
        async with main.app.router.lifespan_context(main.app):
            for index, seconds in enumerate((True, "60", 60.0)):
                with self.subTest(seconds=seconds, type=type(seconds)):
                    status, _ = await self.register(f'coerced-window-{index}',
                                                    rating_window_seconds=seconds)
                    self.assertEqual(status, 422)
            status, data = await self.register('strict-integer-window', rating_window_seconds=60)
            self.assertEqual(status, 201)
            self.assertEqual(data['rating_window_seconds'], 60)
            with closing(event_store.get_connection(initialize=False)) as conn:
                self.assertEqual(conn.execute(
                    "SELECT count(*) FROM exchanges WHERE exchange_id LIKE 'coerced-window-%'"
                ).fetchone()[0], 0)

    async def test_unrepresentable_deadlines_are_rejected_before_registration(self):
        cases = (
            ('duration-overflow', '2026-01-01T12:00:00+00:00', 10**18),
            ('date-overflow', '9999-12-31T23:59:59+00:00', 1),
        )
        async with main.app.router.lifespan_context(main.app):
            with closing(event_store.get_connection(initialize=False)) as conn:
                for exchange_id, completed_at, seconds in cases:
                    with self.subTest(exchange_id=exchange_id):
                        status, _ = await self.register(
                            exchange_id, completed_at=completed_at, rating_window_seconds=seconds,
                        )
                        self.assertEqual(
                            (status, event_store.get_exchange(conn, exchange_id)), (400, None),
                        )

    async def test_registered_offset_timestamp_keeps_the_exact_timeout_boundary(self):
        completed_at = '2026-01-01T12:00:00+05:30'
        async with main.app.router.lifespan_context(main.app):
            status, data = await self.register(
                'offset-boundary', completed_at=completed_at, rating_window_seconds=60,
            )
            self.assertEqual(status, 201)
            self.assertEqual(data['completed_at'], completed_at)
            with closing(event_store.get_connection(initialize=False)) as conn:
                before_due = datetime(2026, 1, 1, 6, 30, 59, 999999, tzinfo=timezone.utc)
                exactly_due = datetime(2026, 1, 1, 6, 31, tzinfo=timezone.utc)
                result = event_store.apply_timeout_defaults(conn, 'offset-boundary', before_due)
                self.assertEqual(result, {
                    'status': 'not_due', 'due_at': '2026-01-01T12:01:00+05:30', 'defaulted': [],
                })
                result = event_store.apply_timeout_defaults(conn, 'offset-boundary', exactly_due)
                self.assertEqual(result, {
                    'status': 'processed', 'due_at': '2026-01-01T12:01:00+05:30',
                    'defaulted': ['alice', 'bob'],
                })

    async def test_omitted_completion_and_window_keep_the_existing_defaults(self):
        async with main.app.router.lifespan_context(main.app):
            before = datetime.now(timezone.utc)
            status, data = await self.register('default-window')
            after = datetime.now(timezone.utc)
            self.assertEqual(status, 201)
            self.assertEqual(data['rating_window_seconds'], 604800)
            completed_at = datetime.fromisoformat(data['completed_at'])
            self.assertEqual(completed_at.tzinfo, timezone.utc)
            self.assertLessEqual(before, completed_at)
            self.assertLessEqual(completed_at, after)


class RatingSubmissionTests(unittest.IsolatedAsyncioTestCase):
    async def submit(self, exchange_id, rated_party, value, comment=None):
        return await request('POST', '/ratings', {
            'exchange_id': exchange_id, 'rater': 'alice', 'rated_party': rated_party,
            'role': 'seller', 'value': value, 'comment': comment,
        })

    async def test_non_integer_json_values_are_rejected_without_persistence(self):
        async with main.app.router.lifespan_context(main.app):
            for index, value in enumerate((True, False, '2', 2.0, 2.5)):
                with self.subTest(value=value):
                    status, _ = await self.submit(f'invalid-{index}', 'invalid-rating-seller', value)
                    self.assertEqual(status, 422)

            status, _ = await request('GET', '/ratings/invalid-rating-seller/seller')
            self.assertEqual(status, 404)

    async def test_all_six_integer_ratings_are_accepted_and_stored(self):
        async with main.app.router.lifespan_context(main.app):
            for value in (-1, 0, 1, 2, 3, 4):
                with self.subTest(value=value):
                    comment = ' '.join(['word'] * 500) if value == -1 else None
                    status, data = await self.submit(f'valid-{value}', 'valid-rating-seller', value, comment)
                    self.assertEqual(status, 201)
                    self.assertEqual(data['submission']['value'], value)

            status, data = await request('GET', '/ratings/valid-rating-seller/seller')
            self.assertEqual(status, 200)
            self.assertEqual(data['distribution'], {'-1': 1, '0': 1, '1': 1, '2': 1, '3': 1, '4': 1})

    async def test_harm_ratings_still_require_a_bounded_comment(self):
        async with main.app.router.lifespan_context(main.app):
            for index, comment in enumerate((None, '  ', ' '.join(['word'] * 501), 'a' * 10_001)):
                with self.subTest(case=index):
                    status, _ = await self.submit(f'harm-{index}', 'harm-rating-seller', -1, comment)
                    self.assertEqual(status, 400)

            status, _ = await request('GET', '/ratings/harm-rating-seller/seller')
            self.assertEqual(status, 404)


class IdentifierValidationTests(unittest.IsolatedAsyncioTestCase):
    async def test_blank_identifiers_are_rejected_before_any_write(self):
        cases = (
            ('/ratings', 'rating_events', {
                'exchange_id': 'rating-check', 'rater': 'alice',
                'rated_party': 'bob', 'role': 'seller',
            }, {'value': 2}),
            ('/exchanges', 'exchanges', {
                'exchange_id': 'registration-check', 'party_a': 'alice',
                'party_b': 'bob', 'role_a': 'buyer', 'role_b': 'seller',
            }, {}),
        )
        async with main.app.router.lifespan_context(main.app):
            with closing(event_store.get_connection(initialize=False)) as conn:
                for path, table, identifiers, extras in cases:
                    count_sql = f'SELECT COUNT(*) FROM {table}'
                    original_count = conn.execute(count_sql).fetchone()[0]
                    for field in identifiers:
                        for index, blank in enumerate(('', ' \t\n', '\u00a0')):
                            with self.subTest(path=path, field=field, blank=blank):
                                payload = {**identifiers, **extras,
                                           'exchange_id': f'{table}-{field}-{index}', field: blank}
                                status, _ = await request('POST', path, payload)
                                self.assertEqual(status, 422)
                    with self.subTest(table=table):
                        self.assertEqual(conn.execute(count_sql).fetchone()[0], original_count)

    async def test_nonblank_identifiers_and_custom_roles_are_stored_verbatim(self):
        exchange = {
            'exchange_id': '  Trade-ABC  ', 'party_a': '  Alice  ',
            'party_b': '  Bob  ', 'role_a': '  Custom Buyer  ',
            'role_b': '  Custom Seller  ',
        }
        rating = {
            'exchange_id': exchange['exchange_id'], 'rater': exchange['party_a'],
            'rated_party': exchange['party_b'], 'role': exchange['role_b'], 'value': 2,
        }

        async with main.app.router.lifespan_context(main.app):
            status, _ = await request('POST', '/exchanges', exchange)
            self.assertEqual(status, 201)
            status, _ = await request('POST', '/ratings', rating)
            self.assertEqual(status, 201)

            with closing(event_store.get_connection(initialize=False)) as conn:
                stored_exchange = event_store.get_exchange(conn, exchange['exchange_id'])
                self.assertEqual({key: stored_exchange[key] for key in exchange}, exchange)
                events = event_store.get_events_for_party_role(conn, rating['rated_party'], rating['role'])
                self.assertEqual([{key: event[key] for key in rating} for event in events], [rating])


if __name__ == '__main__':
    unittest.main()
