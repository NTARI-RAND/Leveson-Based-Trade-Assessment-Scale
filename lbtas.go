// Leveson-Based Trade Assessment Scale (LBTAS)
//
// A rating system for digital commerce based on Nancy Leveson's
// aircraft software assessment methodology.
//
// Copyright (C) 2024 Network Theory Applied Research Institute
// Licensed under GNU Affero General Public License v3.0
//
// This program is free software: you can redistribute it and/or modify
// it under the terms of the GNU Affero General Public License as published by
// the Free Software Foundation, either version 3 of the License, or
// (at your option) any later version.

package main

import (
	"bufio"
	"encoding/csv"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"
)

const (
	Version = "2.0.0"
	Author  = "Network Theory Applied Research Institute"
	License = "AGPL-3.0"
)

var defaultCategories = []string{"reliability", "usability", "performance", "support"}

var ratingDescriptions = map[int]string{
	-1: "No Trust - User was harmed, exploited, or received a product or service with no discipline or malicious intent.",
	0:  "Cynical Satisfaction - Interaction fulfills a basic promise requiring little to no discipline toward user satisfaction.",
	1:  "Basic Promise - Interaction meets all articulated user demands, no more.",
	2:  "Basic Satisfaction - Interaction meets socially acceptable standards exceeding articulated user demands.",
	3:  "No Negative Consequences - Interaction designed to prevent loss, exceed basic quality.",
	4:  "Delight - Interaction anticipates the evolution of user practices and concerns post-transaction.",
}

// ratingLevels is the display order for distributions: best (+4) to worst (-1).
var ratingLevels = []int{4, 3, 2, 1, 0, -1}

// ratingLabels are the short labels for each level.
var ratingLabels = map[int]string{
	4:  "Delight",
	3:  "No Negative Consequences",
	2:  "Basic Satisfaction",
	1:  "Basic Promise",
	0:  "Cynical Satisfaction",
	-1: "No Trust",
}

type Metadata struct {
	Created      string `json:"created"`
	TotalRatings int    `json:"total_ratings"`
}

type ExchangeData struct {
	Reliability []int    `json:"reliability"`
	Usability   []int    `json:"usability"`
	Performance []int    `json:"performance"`
	Support     []int    `json:"support"`
	Metadata    Metadata `json:"_metadata"`
}

type StorageData map[string]ExchangeData

// Distribution is the count of ratings at each level, keyed by level string
// ("-1".."4"). Ratings are never averaged; this is the unit of reputation.
// When marshaled to JSON, Go sorts the string keys to -1,0,1,2,3,4.
type Distribution map[string]int

// CategorySummary is a distribution plus the total number of ratings it counts.
type CategorySummary struct {
	Distribution Distribution `json:"distribution"`
	Total        int          `json:"total"`
}

type RatingSummary map[string]CategorySummary

type SystemReport struct {
	TotalExchanges        int                        `json:"total_exchanges"`
	TotalRatings          int                        `json:"total_ratings"`
	OverallDistribution   Distribution               `json:"overall_distribution"`
	CategoryDistributions map[string]Distribution    `json:"category_distributions"`
	ExchangeDistributions map[string]CategorySummary `json:"exchange_distributions"`
	HarmFlagged           [][]interface{}            `json:"harm_flagged"`
	GeneratedAt           string                     `json:"generated_at"`
}

// newDistribution returns a zeroed distribution with all six level keys present.
func newDistribution() Distribution {
	return Distribution{"-1": 0, "0": 0, "1": 0, "2": 0, "3": 0, "4": 0}
}

// distributionOf counts ratings at each level.
func distributionOf(ratings []int) Distribution {
	d := newDistribution()
	for _, r := range ratings {
		d[strconv.Itoa(r)]++
	}
	return d
}

// formatDistribution renders a distribution best-to-worst, one line per level.
func formatDistribution(d Distribution, indent string) string {
	var b strings.Builder
	for i, level := range ratingLevels {
		var sign string
		switch {
		case level > 0:
			sign = fmt.Sprintf("+%d", level)
		case level == 0:
			sign = " 0"
		default:
			sign = strconv.Itoa(level)
		}
		if i > 0 {
			b.WriteString("\n")
		}
		fmt.Fprintf(&b, "%s%s %-24s: %d", indent, sign, ratingLabels[level], d[strconv.Itoa(level)])
	}
	return b.String()
}

type LevesonRatingSystem struct {
	categories  []string
	storagePath string
	exchanges   StorageData
	// input is the one buffered reader over stdin that every prompt shares.
	// A new bufio.Reader per prompt would buffer piped lines meant for the
	// next category and then drop them.
	input *bufio.Reader
}

func NewLevesonRatingSystem(storagePath string, categories []string) *LevesonRatingSystem {
	system, _ := openLevesonRatingSystem(storagePath, categories)
	return system
}

func openLevesonRatingSystem(storagePath string, categories []string) (*LevesonRatingSystem, error) {
	if len(categories) == 0 {
		categories = make([]string, len(defaultCategories))
		copy(categories, defaultCategories)
	}

	lrs := &LevesonRatingSystem{
		categories:  categories,
		storagePath: storagePath,
		exchanges:   make(StorageData),
	}

	if storagePath == "" {
		return lrs, nil
	}
	return lrs, lrs.loadFromFile()
}

func (lrs *LevesonRatingSystem) loadFromFile() error {
	data, err := os.ReadFile(lrs.storagePath)
	if err != nil {
		if os.IsNotExist(err) {
			return nil
		}
		return err
	}

	if !utf8.Valid(data) {
		return fmt.Errorf("ratings file contains invalid UTF-8")
	}
	if err := validateStorage(data); err != nil {
		return err
	}
	var exchanges StorageData
	if err := json.Unmarshal(data, &exchanges); err != nil {
		return err
	}
	lrs.exchanges = exchanges
	return nil
}

// validateStorage permits omitted legacy fields while rejecting foreign JSON
// documents whose fields could otherwise be discarded by ExchangeData.
func validateStorage(data []byte) error {
	var records map[string]map[string]json.RawMessage
	if err := json.Unmarshal(data, &records); err != nil {
		return err
	}
	if records == nil {
		return fmt.Errorf("ratings must be a JSON object")
	}
	for name, fields := range records {
		if fields == nil {
			return fmt.Errorf("exchange %q must be an object", name)
		}
		for category, raw := range fields {
			if category == "_metadata" {
				var metadata map[string]json.RawMessage
				if err := json.Unmarshal(raw, &metadata); err != nil || metadata == nil {
					return fmt.Errorf("exchange %q has invalid metadata", name)
				}
				continue
			}
			var ratings []int
			if err := json.Unmarshal(raw, &ratings); err != nil {
				return fmt.Errorf("exchange %q category %q: %w", name, category, err)
			}
		}
	}
	return nil
}

func (lrs *LevesonRatingSystem) saveToFile() error {
	if lrs.storagePath == "" {
		return nil
	}

	data, err := json.MarshalIndent(lrs.exchanges, "", "  ")
	if err != nil {
		return err
	}

	return os.WriteFile(lrs.storagePath, data, 0644)
}

func (lrs *LevesonRatingSystem) AddExchange(name string) error {
	if _, exists := lrs.exchanges[name]; exists {
		return fmt.Errorf("exchange '%s' already exists", name)
	}

	lrs.exchanges[name] = ExchangeData{
		Reliability: []int{},
		Usability:   []int{},
		Performance: []int{},
		Support:     []int{},
		Metadata: Metadata{
			Created:      time.Now().Format(time.RFC3339),
			TotalRatings: 0,
		},
	}

	return lrs.saveToFile()
}

func (lrs *LevesonRatingSystem) AddRating(exchangeName, criterion string, rating int) error {
	if err := lrs.appendRating(exchangeName, criterion, rating); err != nil {
		return err
	}
	return lrs.saveToFile()
}

// appendRating validates and records one rating in memory without saving.
func (lrs *LevesonRatingSystem) appendRating(exchangeName, criterion string, rating int) error {
	exchange, exists := lrs.exchanges[exchangeName]
	if !exists {
		return fmt.Errorf("exchange '%s' does not exist", exchangeName)
	}

	if !contains(lrs.categories, criterion) {
		return fmt.Errorf("criterion '%s' not in valid categories: %v", criterion, lrs.categories)
	}

	if rating < -1 || rating > 4 {
		return fmt.Errorf("rating must be between -1 and 4, got %d", rating)
	}

	switch criterion {
	case "reliability":
		exchange.Reliability = append(exchange.Reliability, rating)
	case "usability":
		exchange.Usability = append(exchange.Usability, rating)
	case "performance":
		exchange.Performance = append(exchange.Performance, rating)
	case "support":
		exchange.Support = append(exchange.Support, rating)
	}

	exchange.Metadata.TotalRatings++
	lrs.exchanges[exchangeName] = exchange
	return nil
}

func (lrs *LevesonRatingSystem) GetRating(criterion string) (int, error) {
	if lrs.input == nil {
		lrs.input = bufio.NewReader(os.Stdin)
	}

	fmt.Printf("\nRate %s:\n", strings.Title(criterion))
	fmt.Println(strings.Repeat("=", 50))

	for rating := 4; rating >= -1; rating-- {
		fmt.Printf(" %2d: %s\n", rating, ratingDescriptions[rating])
	}

	fmt.Println(strings.Repeat("=", 50))

	for {
		fmt.Printf("Enter your rating for %s (-1 to 4): ", strings.Title(criterion))
		input, err := lrs.input.ReadString('\n')
		// A final line without a newline still counts as an answer; only
		// end of input with nothing read means no answer is coming.
		if err != nil && (err != io.EOF || input == "") {
			fmt.Println()
			if err == io.EOF {
				return 0, fmt.Errorf("input ended before a rating was entered for %s", strings.Title(criterion))
			}
			return 0, fmt.Errorf("read rating for %s: %w", strings.Title(criterion), err)
		}
		input = strings.TrimSpace(input)

		rating, err := strconv.Atoi(input)
		if err == nil && rating >= -1 && rating <= 4 {
			return rating, nil
		}

		fmt.Println("Please enter a rating between -1 and 4.")
	}
}

func (lrs *LevesonRatingSystem) RateExchange(name string) error {
	if _, exists := lrs.exchanges[name]; !exists {
		return fmt.Errorf("exchange '%s' does not exist", name)
	}

	fmt.Printf("\nRating '%s' using Leveson-Based Trade Assessment Scale\n", name)
	fmt.Println(strings.Repeat("=", 60))

	// Collect every category before recording any, so input that ends
	// partway leaves the exchange and the ratings file unchanged.
	ratings := make([]int, 0, len(lrs.categories))
	for _, criterion := range lrs.categories {
		rating, err := lrs.GetRating(criterion)
		if err != nil {
			return err
		}
		ratings = append(ratings, rating)
	}

	for i, criterion := range lrs.categories {
		if err := lrs.appendRating(name, criterion, ratings[i]); err != nil {
			return err
		}
	}
	if err := lrs.saveToFile(); err != nil {
		return err
	}

	fmt.Printf("\nRating completed for '%s'!\n", name)
	return nil
}

func (lrs *LevesonRatingSystem) ViewRatings(name string) (RatingSummary, error) {
	exchange, exists := lrs.exchanges[name]
	if !exists {
		return nil, fmt.Errorf("exchange '%s' does not exist", name)
	}

	summary := make(RatingSummary)

	categoryRatings := map[string][]int{
		"reliability": exchange.Reliability,
		"usability":   exchange.Usability,
		"performance": exchange.Performance,
		"support":     exchange.Support,
	}

	for _, criterion := range lrs.categories {
		ratings := categoryRatings[criterion]
		summary[criterion] = CategorySummary{
			Distribution: distributionOf(ratings),
			Total:        len(ratings),
		}
	}

	return summary, nil
}

func (lrs *LevesonRatingSystem) GetAllExchanges() []string {
	exchanges := make([]string, 0, len(lrs.exchanges))
	for name := range lrs.exchanges {
		exchanges = append(exchanges, name)
	}
	sort.Strings(exchanges)
	return exchanges
}

func (lrs *LevesonRatingSystem) GenerateReport() SystemReport {
	totalExchanges := len(lrs.exchanges)

	if totalExchanges == 0 {
		categoryDist := make(map[string]Distribution)
		for _, category := range lrs.categories {
			categoryDist[category] = newDistribution()
		}
		return SystemReport{
			TotalExchanges:        0,
			TotalRatings:          0,
			OverallDistribution:   newDistribution(),
			CategoryDistributions: categoryDist,
			ExchangeDistributions: map[string]CategorySummary{},
			HarmFlagged:           [][]interface{}{},
			GeneratedAt:           time.Now().Format(time.RFC3339),
		}
	}

	var overall []int
	categoryTotals := make(map[string][]int)
	for _, category := range lrs.categories {
		categoryTotals[category] = []int{}
	}

	exchangeDistributions := make(map[string]CategorySummary)
	harmCounts := make(map[string]int)

	for exchangeName, exchangeData := range lrs.exchanges {
		var exchangeRatings []int

		categoryRatings := map[string][]int{
			"reliability": exchangeData.Reliability,
			"usability":   exchangeData.Usability,
			"performance": exchangeData.Performance,
			"support":     exchangeData.Support,
		}

		for _, category := range lrs.categories {
			ratings := categoryRatings[category]
			categoryTotals[category] = append(categoryTotals[category], ratings...)
			exchangeRatings = append(exchangeRatings, ratings...)
			overall = append(overall, ratings...)
		}

		dist := distributionOf(exchangeRatings)
		exchangeDistributions[exchangeName] = CategorySummary{
			Distribution: dist,
			Total:        len(exchangeRatings),
		}
		if dist["-1"] > 0 {
			harmCounts[exchangeName] = dist["-1"]
		}
	}

	categoryDistributions := make(map[string]Distribution)
	for _, category := range lrs.categories {
		categoryDistributions[category] = distributionOf(categoryTotals[category])
	}

	// Sort harm-flagged exchanges by -1 count descending, then name for stability.
	harmNames := make([]string, 0, len(harmCounts))
	for name := range harmCounts {
		harmNames = append(harmNames, name)
	}
	sort.Slice(harmNames, func(i, j int) bool {
		if harmCounts[harmNames[i]] != harmCounts[harmNames[j]] {
			return harmCounts[harmNames[i]] > harmCounts[harmNames[j]]
		}
		return harmNames[i] < harmNames[j]
	})
	harmFlagged := make([][]interface{}, 0, len(harmNames))
	for _, name := range harmNames {
		harmFlagged = append(harmFlagged, []interface{}{name, harmCounts[name]})
	}

	return SystemReport{
		TotalExchanges:        totalExchanges,
		TotalRatings:          len(overall),
		OverallDistribution:   distributionOf(overall),
		CategoryDistributions: categoryDistributions,
		ExchangeDistributions: exchangeDistributions,
		HarmFlagged:           harmFlagged,
		GeneratedAt:           time.Now().Format(time.RFC3339),
	}
}

func (lrs *LevesonRatingSystem) ExportToJSON(outputPath string) error {
	data, err := json.MarshalIndent(lrs.exchanges, "", "  ")
	if err != nil {
		return err
	}
	return os.WriteFile(outputPath, data, 0644)
}

// ExportToCSV replaces outputPath only once the export is complete. Symbolic
// links are followed and an existing report keeps its mode. A target that
// cannot be replaced, such as /dev/stdout, is written directly.
func (lrs *LevesonRatingSystem) ExportToCSV(outputPath string) error {
	info, err := os.Stat(outputPath)
	if err != nil && !os.IsNotExist(err) {
		return err
	}
	target := outputPath
	if resolved, linkErr := filepath.EvalSymlinks(outputPath); linkErr == nil {
		target = resolved
	}
	link, linkErr := os.Lstat(outputPath)
	dangling := info == nil && linkErr == nil && link.Mode()&os.ModeSymlink != 0
	if dangling || (info != nil && !info.Mode().IsRegular()) || strings.HasPrefix(target, "/dev/") {
		// Write-only: a pipe behind /dev/stdout cannot be opened for reading.
		file, err := os.OpenFile(outputPath, os.O_WRONLY|os.O_CREATE|os.O_TRUNC, 0666)
		if err != nil {
			return err
		}
		return lrs.writeCSV(file)
	}

	// A new report gets the default mode. A replacement stays private until done.
	createMode := os.FileMode(0666)
	if info != nil {
		createMode = 0600
		// Opening without truncating refuses a report this user cannot write.
		existing, err := os.OpenFile(target, os.O_WRONLY, 0)
		if err != nil {
			return err
		}
		existing.Close()
	}
	temporary := filepath.Join(filepath.Dir(target), fmt.Sprintf(".lbtas-csv-%d-%d", os.Getpid(), time.Now().UnixNano()))
	file, err := os.OpenFile(temporary, os.O_WRONLY|os.O_CREATE|os.O_EXCL, createMode)
	if err != nil {
		return err
	}
	defer os.Remove(temporary)
	if err := lrs.writeCSV(file); err != nil {
		return err
	}
	if info != nil {
		if err := os.Chmod(temporary, info.Mode().Perm()); err != nil {
			return err
		}
	}
	return os.Rename(temporary, target)
}

// writeCSV writes every rating to file and closes it, reporting the first error.
func (lrs *LevesonRatingSystem) writeCSV(file *os.File) error {
	defer file.Close()
	writer := csv.NewWriter(file)
	if err := writer.Write([]string{"exchange", "category", "rating", "index"}); err != nil {
		return err
	}

	for exchangeName, exchangeData := range lrs.exchanges {
		categoryRatings := map[string][]int{
			"reliability": exchangeData.Reliability,
			"usability":   exchangeData.Usability,
			"performance": exchangeData.Performance,
			"support":     exchangeData.Support,
		}

		for _, category := range lrs.categories {
			ratings := categoryRatings[category]
			for i, rating := range ratings {
				if err := writer.Write([]string{
					exchangeName,
					category,
					strconv.Itoa(rating),
					strconv.Itoa(i + 1),
				}); err != nil {
					return err
				}
			}
		}
	}

	writer.Flush()
	if err := writer.Error(); err != nil {
		return err
	}
	return file.Close()
}

func contains(slice []string, item string) bool {
	for _, s := range slice {
		if s == item {
			return true
		}
	}
	return false
}

// createdOrUnknown returns the stored creation date, or "unknown" when it is
// missing (e.g. a hand-edited or foreign-written storage file with no
// _metadata). Matches the Python/Rust/TypeScript fallback.
func createdOrUnknown(created string) string {
	if created == "" {
		return "unknown"
	}
	return created
}

func main() {
	flags := flag.NewFlagSet("lbtas", flag.ExitOnError)
	storage := flags.String("storage", "lbtas_ratings.json", "ratings file")
	flags.Usage = func() {
		fmt.Println("LBTAS - Leveson-Based Trade Assessment Scale")
		fmt.Println("\nUsage:")
		fmt.Println("  lbtas scale")
		fmt.Println("  lbtas rate <exchange>")
		fmt.Println("  lbtas add <exchange> <criterion> <rating>")
		fmt.Println("  lbtas view <exchange>")
		fmt.Println("  lbtas list")
		fmt.Println("  lbtas report")
		fmt.Println("  lbtas export <format> <output>")
		fmt.Println("\nUse --storage <path> before the command to select a ratings file (default: lbtas_ratings.json).")
	}
	_ = flags.Parse(os.Args[1:])
	if *storage == "" {
		fmt.Fprintln(os.Stderr, "Error: --storage requires a non-empty path argument")
		os.Exit(2)
	}

	args := flags.Args()
	if len(args) == 0 {
		flags.Usage()
		return
	}
	command := args[0]
	if command == "scale" {
		for _, level := range ratingLevels {
			sign := ""
			if level > 0 {
				sign = "+"
			}
			fmt.Printf("%s%d: %s\n", sign, level, ratingDescriptions[level])
		}
		fmt.Println("\nRatings are never averaged. A rating of -1 records harm.")
		return
	}

	system, err := openLevesonRatingSystem(*storage, nil)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Could not load ratings from %s: %v\n", *storage, err)
		os.Exit(1)
	}
	commandArgs := args[1:]

	switch command {
	case "rate":
		rateCommand(system, commandArgs)
	case "add":
		addCommand(system, commandArgs)
	case "view":
		viewCommand(system, commandArgs)
	case "list":
		listCommand(system)
	case "report":
		reportCommand(system)
	case "export":
		exportCommand(system, commandArgs)
	default:
		fmt.Printf("Unknown command: %s\n", command)
		os.Exit(1)
	}
}

func rateCommand(system *LevesonRatingSystem, args []string) {
	if len(args) < 1 {
		fmt.Println("Error: Exchange name required")
		os.Exit(1)
	}
	exchange := args[0]
	if _, exists := system.exchanges[exchange]; !exists {
		if err := system.AddExchange(exchange); err != nil {
			fmt.Printf("Error: %v\n", err)
			os.Exit(1)
		}
	}
	if err := system.RateExchange(exchange); err != nil {
		fmt.Printf("Error: %v\n", err)
		os.Exit(1)
	}
}

func addCommand(system *LevesonRatingSystem, args []string) {
	if len(args) < 3 {
		fmt.Println("Error: exchange, criterion, and rating required")
		os.Exit(1)
	}
	exchange := args[0]
	criterion := args[1]
	rating, err := strconv.Atoi(args[2])
	if err != nil {
		fmt.Printf("Error: invalid rating: %v\n", err)
		os.Exit(1)
	}

	if _, exists := system.exchanges[exchange]; !exists {
		if err := system.AddExchange(exchange); err != nil {
			fmt.Printf("Error: %v\n", err)
			os.Exit(1)
		}
	}

	if err := system.AddRating(exchange, criterion, rating); err != nil {
		fmt.Printf("Error: %v\n", err)
		os.Exit(1)
	}
	fmt.Printf("Added rating %d for %s to %s\n", rating, criterion, exchange)
}

func viewCommand(system *LevesonRatingSystem, args []string) {
	if len(args) < 1 {
		fmt.Println("Error: Exchange name required")
		os.Exit(1)
	}
	exchange := args[0]
	ratings, err := system.ViewRatings(exchange)
	if err != nil {
		fmt.Printf("Error: %v\n", err)
		os.Exit(1)
	}

	created := createdOrUnknown(system.exchanges[exchange].Metadata.Created)
	exchangeTotal := 0
	for _, criterion := range system.categories {
		exchangeTotal += ratings[criterion].Total
	}

	fmt.Printf("\nRatings for '%s':\n", exchange)
	fmt.Println(strings.Repeat("=", 40))
	fmt.Printf("In service since: %s\n", created)
	fmt.Printf("Total ratings (transaction volume): %d\n", exchangeTotal)
	for _, criterion := range system.categories {
		block := ratings[criterion]
		fmt.Printf("\n%s (total: %d):\n", strings.Title(criterion), block.Total)
		fmt.Println(formatDistribution(block.Distribution, "  "))
	}
}

func listCommand(system *LevesonRatingSystem) {
	exchanges := system.GetAllExchanges()
	if len(exchanges) == 0 {
		fmt.Println("No exchanges registered.")
	} else {
		fmt.Println("Registered exchanges:")
		for _, exchange := range exchanges {
			ratings, _ := system.ViewRatings(exchange)
			total := 0
			harm := 0
			for _, criterion := range system.categories {
				total += ratings[criterion].Total
				harm += ratings[criterion].Distribution["-1"]
			}
			line := fmt.Sprintf("  %s (%d ratings)", exchange, total)
			if harm > 0 {
				line += fmt.Sprintf(", %dx -1 No Trust", harm)
			}
			fmt.Println(line)
		}
	}
}

func reportCommand(system *LevesonRatingSystem) {
	report := system.GenerateReport()
	fmt.Println("\nLBTAS System Report")
	fmt.Println(strings.Repeat("=", 50))
	fmt.Printf("Total exchanges: %d\n", report.TotalExchanges)
	fmt.Printf("Total ratings (transaction volume): %d\n", report.TotalRatings)

	fmt.Println("\nOverall distribution:")
	fmt.Println(formatDistribution(report.OverallDistribution, "  "))

	fmt.Println("\nCategory distributions:")
	for _, category := range system.categories {
		fmt.Printf("  %s:\n", strings.Title(category))
		fmt.Println(formatDistribution(report.CategoryDistributions[category], "    "))
	}

	if len(report.ExchangeDistributions) > 0 {
		fmt.Println("\nPer-exchange distributions:")
		for _, exchange := range system.GetAllExchanges() {
			block, ok := report.ExchangeDistributions[exchange]
			if !ok {
				continue
			}
			created := createdOrUnknown(system.exchanges[exchange].Metadata.Created)
			fmt.Printf("  %s (transaction volume: %d, in service since: %s):\n", exchange, block.Total, created)
			fmt.Println(formatDistribution(block.Distribution, "    "))
		}
	}

	if len(report.HarmFlagged) > 0 {
		fmt.Println("\nHarm-flagged exchanges (received -1 No Trust):")
		for _, entry := range report.HarmFlagged {
			fmt.Printf("  %s: %vx -1\n", entry[0], entry[1])
		}
	}
}

func exportCommand(system *LevesonRatingSystem, args []string) {
	if len(args) < 2 {
		fmt.Println("Error: format and output path required")
		os.Exit(1)
	}
	format := args[0]
	output := args[1]

	var err error
	switch format {
	case "json":
		err = system.ExportToJSON(output)
	case "csv":
		err = system.ExportToCSV(output)
	default:
		fmt.Println("Error: format must be json or csv")
		os.Exit(1)
	}

	if err != nil {
		fmt.Printf("Error: %v\n", err)
		os.Exit(1)
	}
	fmt.Printf("Exported to %s\n", output)
}
