package soc

import (
	"context"
	"fmt"
	"sync"
)

var printMu sync.Mutex

func printLine(format string, args ...any) {
	printMu.Lock()
	defer printMu.Unlock()
	fmt.Printf(format, args...)
}

func PrintIdentity(ctx context.Context) error {
	src, err := Source(ctx)
	if err != nil {
		return err
	}
	defer src.Close()
	svid, err := src.GetX509SVID()
	if err != nil {
		return err
	}
	Print(map[string]any{"spiffe_id": svid.ID.String(), "expires": svid.Certificates[0].NotAfter.UTC()})
	return nil
}
