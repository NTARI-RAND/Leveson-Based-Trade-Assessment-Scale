// Licensed under GNU Affero General Public License v3.0.
package main

import (
	"fmt"
	"os"
	"testing"
)

func TestAddCommandDoesNotAllocateExchangeList(t *testing.T) {
	const exchangeCount = 50_000
	system := NewLevesonRatingSystem("", nil)
	system.exchanges = make(StorageData, exchangeCount)
	for i := 0; i < exchangeCount; i++ {
		system.exchanges[fmt.Sprintf("exchange-%05d", i)] = ExchangeData{}
	}
	const target = "exchange-49999"
	initial := ExchangeData{Reliability: make([]int, 0, 1)}
	args := []string{"lbtas", "add", target, "reliability", "3"}

	output, err := os.OpenFile(os.DevNull, os.O_WRONLY, 0)
	if err != nil {
		t.Fatal(err)
	}
	stdout := os.Stdout
	os.Stdout = output
	t.Cleanup(func() {
		os.Stdout = stdout
		_ = output.Close()
	})

	result := testing.Benchmark(func(b *testing.B) {
		for i := 0; i < b.N; i++ {
			system.exchanges[target] = initial
			addCommand(system, args)
		}
	})
	if got := result.AllocedBytesPerOp(); got >= 32*1024 {
		t.Errorf("add allocated %d bytes with %d loaded exchanges; expected less than 32 KiB", got, exchangeCount)
	}
	if got := system.exchanges[target].Reliability; len(got) != 1 || got[0] != 3 {
		t.Errorf("added ratings = %v, want [3]", got)
	}
}
