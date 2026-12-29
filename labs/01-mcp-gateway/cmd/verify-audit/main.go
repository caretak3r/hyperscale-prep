package main

import (
	"context"
	"fmt"
	"os"

	"github.com/caretak3r/hyperscale-prep/labs/01-mcp-gateway/internal/soc"
)

func main() {
	if err := soc.CLI(context.Background(), "verify-audit", os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
