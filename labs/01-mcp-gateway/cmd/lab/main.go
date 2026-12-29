package main

import (
	"context"
	"fmt"
	"log/slog"
	"os"
	"os/signal"
	"syscall"

	"github.com/caretak3r/hyperscale-prep/labs/01-mcp-gateway/internal/soc"
)

func main() {
	slog.SetDefault(slog.New(slog.NewJSONHandler(os.Stderr, nil)))
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	if len(os.Args) < 2 {
		fmt.Fprintln(os.Stderr, "usage: lab gateway|mock|mock-open|keys|fga-init|identity|whoami|tools|call|route|kill|unkill|state|action|approve|graduate|verify-audit|audit-integrity|metrics|demo [flags]")
		os.Exit(2)
	}
	var err error
	switch os.Args[1] {
	case "gateway":
		err = soc.RunGateway(ctx)
	case "mock":
		err = soc.RunMock(ctx, false)
	case "mock-open":
		err = soc.RunMock(ctx, true)
	case "demo":
		if len(os.Args) != 3 {
			err = fmt.Errorf("usage: lab demo 1|2|3|autonomy")
		} else {
			err = soc.Demo(ctx, os.Args[2])
		}
	case "identity":
		err = soc.PrintIdentity(ctx)
	default:
		err = soc.CLI(ctx, os.Args[1], os.Args[2:])
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
