// Reproducible external stdlib benchmark: Go math/big.Int.Exp (2048-bit, 25 pairs).
// Usage:
//   go run scripts/bench_external/bench_go.go
//   go run scripts/bench_external/bench_go.go --vectors path/to/vectors.json
package main

import (
	"crypto/rand"
	"encoding/json"
	"flag"
	"fmt"
	"math/big"
	mrand "math/rand"
	"os"
	"runtime"
	"sort"
	"time"
)

type Vectors struct {
	P         string   `json:"p"`
	Bases     []string `json:"bases"`
	Exponents []string `json:"exponents"`
}

func mustBigIntDec(s string) *big.Int {
	v, ok := new(big.Int).SetString(s, 10)
	if !ok {
		panic("invalid decimal integer: " + s)
	}
	return v
}

func loadOrGenerateVectors(path string) (*big.Int, []*big.Int, []*big.Int, string) {
	if path != "" {
		raw, err := os.ReadFile(path)
		if err != nil {
			panic(err)
		}
		var vec Vectors
		if err := json.Unmarshal(raw, &vec); err != nil {
			panic(err)
		}
		p := mustBigIntDec(vec.P)
		bases := make([]*big.Int, len(vec.Bases))
		for i, s := range vec.Bases {
			bases[i] = mustBigIntDec(s)
		}
		exps := make([]*big.Int, len(vec.Exponents))
		for i, s := range vec.Exponents {
			exps[i] = mustBigIntDec(s)
		}
		return p, bases, exps, "shared_vectors"
	}

	// Standalone fallback: deterministic 2048-bit prime + 5 bases x 5 exponents
	rng := mrand.New(mrand.NewSource(42))
	p, err := rand.Prime(rng, 2048)
	if err != nil {
		panic(err)
	}
	bases := make([]*big.Int, 5)
	exps := make([]*big.Int, 5)
	for i := 0; i < 5; i++ {
		b, err := rand.Int(rng, p)
		if err != nil {
			panic(err)
		}
		e := make([]byte, 256)
		if _, err := rng.Read(e); err != nil {
			panic(err)
		}
		bases[i] = b
		exps[i] = new(big.Int).SetBytes(e)
	}
	return p, bases, exps, "standalone_seed_42"
}

func main() {
	vectorsPath := flag.String("vectors", "", "Optional JSON file with shared p, bases, exponents (decimal strings)")
	rounds := flag.Int("rounds", 20, "Number of timed rounds after warmup")
	flag.Parse()

	p, bases, exps, source := loadOrGenerateVectors(*vectorsPath)
	pairs := len(bases) * len(exps)

	sink := new(big.Int)
	runOnce := func() float64 {
		t0 := time.Now()
		for _, b := range bases {
			for _, e := range exps {
				sink.Exp(b, e, p)
			}
		}
		return time.Since(t0).Seconds()
	}

	// Warmup
	_ = runOnce()

	samples := make([]float64, *rounds)
	for r := 0; r < *rounds; r++ {
		samples[r] = runOnce()
	}
	sort.Float64s(samples)
	var median float64
	if len(samples)%2 == 1 {
		median = samples[len(samples)/2]
	} else {
		median = 0.5 * (samples[len(samples)/2-1] + samples[len(samples)/2])
	}
	mean := 0.0
	for _, s := range samples {
		mean += s
	}
	mean /= float64(len(samples))

	out := map[string]any{
		"go_version":   runtime.Version(),
		"pairs":        pairs,
		"rounds":       *rounds,
		"source":       source,
		"median_sec":   median,
		"mean_sec":     mean,
		"min_sec":      samples[0],
		"max_sec":      samples[len(samples)-1],
		"ms_per_call":  (median / float64(pairs)) * 1000.0,
		"sink_bit_len": sink.BitLen(),
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	if err := enc.Encode(out); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
