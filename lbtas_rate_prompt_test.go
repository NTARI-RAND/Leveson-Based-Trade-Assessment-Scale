// Licensed under GNU Affero General Public License v3.0.
package main

import (
	"bytes"
	"context"
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"slices"
	"strings"
	"testing"
	"time"
)

const ratePromptStore = `{
  "kept": {
    "_metadata": {"created": "2026-01-01T00:00:00Z", "total_ratings": 1},
    "reliability": [2], "usability": [], "performance": [], "support": []
  }
}
`

func TestRatePromptReadsPipedInput(t *testing.T) {
	binary := filepath.Join(t.TempDir(), "lbtas")
	if runtime.GOOS == "windows" {
		binary += ".exe"
	}
	if output, err := exec.Command("go", "build", "-o", binary, ".").CombinedOutput(); err != nil {
		t.Fatalf("build CLI: %v\n%s", err, output)
	}

	// rate runs `lbtas rate kept` against a fresh copy of ratePromptStore
	// with stdin piped in. The timeout catches a prompt that loops at end
	// of input instead of returning.
	rate := func(t *testing.T, stdin string) (string, int, string) {
		t.Helper()
		dir := t.TempDir()
		store := filepath.Join(dir, "lbtas_ratings.json")
		if err := os.WriteFile(store, []byte(ratePromptStore), 0o600); err != nil {
			t.Fatal(err)
		}
		ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		defer cancel()
		cmd := exec.CommandContext(ctx, binary, "rate", "kept")
		cmd.Dir = dir
		cmd.Stdin = strings.NewReader(stdin)
		var output bytes.Buffer
		cmd.Stdout = &output
		cmd.Stderr = &output
		err := cmd.Run()
		if ctx.Err() != nil {
			t.Fatalf("rate did not exit within 10s for input %q", stdin)
		}
		code := 0
		if exitErr, ok := err.(*exec.ExitError); ok {
			code = exitErr.ExitCode()
		} else if err != nil {
			t.Fatal(err)
		}
		return output.String(), code, store
	}

	readKept := func(t *testing.T, store string) map[string][]int {
		t.Helper()
		data, err := os.ReadFile(store)
		if err != nil {
			t.Fatal(err)
		}
		var parsed map[string]map[string]json.RawMessage
		if err := json.Unmarshal(data, &parsed); err != nil {
			t.Fatal(err)
		}
		ratings := map[string][]int{}
		for _, category := range defaultCategories {
			var values []int
			if err := json.Unmarshal(parsed["kept"][category], &values); err != nil {
				t.Fatal(err)
			}
			ratings[category] = values
		}
		var metadata struct {
			TotalRatings int `json:"total_ratings"`
		}
		if err := json.Unmarshal(parsed["kept"]["_metadata"], &metadata); err != nil {
			t.Fatal(err)
		}
		ratings["total"] = []int{metadata.TotalRatings}
		return ratings
	}

	requireRatings := func(t *testing.T, got map[string][]int, want map[string][]int) {
		t.Helper()
		for key, values := range want {
			if !slices.Equal(got[key], values) {
				t.Errorf("%s = %v, want %v", key, got[key], values)
			}
		}
	}

	t.Run("stores four ratings piped in one write", func(t *testing.T) {
		output, code, store := rate(t, "3\n-1\n4\n0\n")
		if code != 0 {
			t.Fatalf("exit status %d\n%s", code, output)
		}
		if !strings.Contains(output, "Rating completed for 'kept'!") {
			t.Fatalf("missing completion message\n%s", output)
		}
		requireRatings(t, readKept(t, store), map[string][]int{
			"reliability": {2, 3}, "usability": {-1}, "performance": {4}, "support": {0}, "total": {5},
		})
	})

	t.Run("asks the same category again after an invalid line", func(t *testing.T) {
		output, code, store := rate(t, "9\n3\n2\n4\n1\n")
		if code != 0 {
			t.Fatalf("exit status %d\n%s", code, output)
		}
		if !strings.Contains(output, "Please enter a rating between -1 and 4.") {
			t.Fatalf("missing re-prompt\n%s", output)
		}
		requireRatings(t, readKept(t, store), map[string][]int{
			"reliability": {2, 3}, "usability": {2}, "performance": {4}, "support": {1}, "total": {5},
		})
	})

	for _, stdin := range []string{"3\n", "3", ""} {
		t.Run("fails when input ends early "+strings.ReplaceAll(stdin, "\n", `\n`), func(t *testing.T) {
			output, code, store := rate(t, stdin)
			if code == 0 {
				t.Fatalf("exit status 0\n%s", output)
			}
			if !strings.Contains(output, "input ended before a rating was entered for") {
				t.Fatalf("missing end-of-input message\n%s", output)
			}
			if strings.Contains(output, "Rating completed") {
				t.Fatalf("printed completion message\n%s", output)
			}
			data, err := os.ReadFile(store)
			if err != nil {
				t.Fatal(err)
			}
			if string(data) != ratePromptStore {
				t.Fatalf("ratings file changed:\n%s", data)
			}
		})
	}
}
