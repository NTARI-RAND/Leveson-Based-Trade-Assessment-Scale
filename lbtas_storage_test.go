// Licensed under GNU Affero General Public License v3.0.
package main

import (
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"slices"
	"strings"
	"testing"
)

func TestCLIStorage(t *testing.T) {
	binary := filepath.Join(t.TempDir(), "lbtas")
	if runtime.GOOS == "windows" {
		binary += ".exe"
	}
	if output, err := exec.Command("go", "build", "-o", binary, ".").CombinedOutput(); err != nil {
		t.Fatalf("build CLI: %v\n%s", err, output)
	}

	t.Run("reads and writes only the selected store", func(t *testing.T) {
		dir := t.TempDir()
		run := func(args ...string) string {
			t.Helper()
			cmd := exec.Command(binary, args...)
			cmd.Dir = dir
			output, err := cmd.CombinedOutput()
			if err != nil {
				t.Fatalf("%v: %v\n%s", args, err, output)
			}
			return string(output)
		}
		read := func(name string) []byte {
			t.Helper()
			data, err := os.ReadFile(filepath.Join(dir, name))
			if err != nil {
				t.Fatal(err)
			}
			return data
		}
		requireRatings := func(name string, want ...int) {
			t.Helper()
			var store map[string]struct {
				Reliability []int `json:"reliability"`
			}
			if err := json.Unmarshal(read(name), &store); err != nil {
				t.Fatal(err)
			}
			if got := store["service"].Reliability; !slices.Equal(got, want) {
				t.Fatalf("ratings in %s = %v, want %v", name, got, want)
			}
		}

		const defaultFile = "lbtas_ratings.json"
		const backupFile = "ratings backup.json"
		run("add", "service", "reliability", "2")
		defaultBefore := read(defaultFile)
		run("--storage", backupFile, "add", "service", "reliability", "4")
		if !slices.Equal(read(defaultFile), defaultBefore) {
			t.Fatal("adding to the backup changed the default store")
		}

		backupBefore := read(backupFile)
		requireRatings(backupFile, 4)
		if got := run("--storage="+backupFile, "view", "service"); !strings.Contains(strings.Join(strings.Fields(got), " "), "+4 Delight : 1") {
			t.Fatalf("backup view omitted its +4 rating:\n%s", got)
		}
		if got := run("view", "service"); !strings.Contains(strings.Join(strings.Fields(got), " "), "+2 Basic Satisfaction : 1") {
			t.Fatalf("default view omitted its +2 rating:\n%s", got)
		}
		if !slices.Equal(read(backupFile), backupBefore) || !slices.Equal(read(defaultFile), defaultBefore) {
			t.Fatal("view changed a ratings file")
		}
		run("add", "service", "reliability", "-1")
		requireRatings(defaultFile, 2, -1)
		if !slices.Equal(read(backupFile), backupBefore) {
			t.Fatal("adding to the default store changed the backup")
		}
	})

	t.Run("rejects a missing storage path", func(t *testing.T) {
		for _, option := range []string{"--storage", "--storage="} {
			cmd := exec.Command(binary, option)
			cmd.Dir = t.TempDir()
			output, err := cmd.CombinedOutput()
			if err == nil || !strings.Contains(string(output), "storage") ||
				!strings.Contains(string(output), "argument") {
				t.Fatalf("%s: err = %v, output = %q", option, err, output)
			}
		}
	})
}
