package main

import (
	"strings"
	"testing"
)

func TestRoundRobin(t *testing.T) {
	for i, want := range []string{"a\nc\n", "b\nd\n"} {
		var out strings.Builder
		if err := partition(strings.NewReader("a\nb\nc\nd\n"), &out, i, 2); err != nil || out.String() != want {
			t.Fatal(err, out.String())
		}
	}
}
func TestInvalid(t *testing.T) {
	var out strings.Builder
	if partition(strings.NewReader("a\na\n"), &out, 0, 1) == nil {
		t.Fatal("duplicate")
	}
	if partition(strings.NewReader(""), &out, 1, 1) == nil {
		t.Fatal("range")
	}
}
