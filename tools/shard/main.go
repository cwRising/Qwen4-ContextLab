// Split a stable cell list into disjoint sequential batches for restarts.
package main

import (
	"bufio"
	"flag"
	"fmt"
	"io"
	"os"
)

func partition(in io.Reader, out io.Writer, index, parts int) error {
	if parts < 1 || index < 0 || index >= parts {
		return fmt.Errorf("require 0 <= index < parts")
	}
	scan := bufio.NewScanner(in)
	seen := map[string]bool{}
	for scan.Scan() {
		key := scan.Text()
		if key == "" || seen[key] {
			return fmt.Errorf("blank or duplicate cell %q", key)
		}
		if len(seen)%parts == index {
			if _, err := fmt.Fprintln(out, key); err != nil {
				return err
			}
		}
		seen[key] = true
	}
	return scan.Err()
}

func main() {
	i := flag.Int("index", 0, "zero-based batch number")
	n := flag.Int("parts", 1, "total batches")
	flag.Parse()
	if err := partition(os.Stdin, os.Stdout, *i, *n); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
