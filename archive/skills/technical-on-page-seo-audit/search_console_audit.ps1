param(
    [Parameter(Mandatory)][string]$CoverageCsv,
    [Parameter(Mandatory)][string]$PerformanceCsv,
    [Parameter(Mandatory)][string[]]$InspectionCsv,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [Parameter(Mandatory)][string]$Property,
    [Parameter(Mandatory)][datetime]$StartDate,
    [Parameter(Mandatory)][datetime]$EndDate
)
$ErrorActionPreference = 'Stop'

$performance = [Collections.Generic.Dictionary[string,object]]::new([StringComparer]::Ordinal)
foreach ($row in (Import-Csv -LiteralPath $PerformanceCsv)) {
    $performance.Add($row.url, $row)
}
$inspection = [Collections.Generic.Dictionary[string,object]]::new([StringComparer]::Ordinal)
foreach ($path in $InspectionCsv) {
    foreach ($row in (Import-Csv -LiteralPath $path)) {
        if ($row.coverageState -or $row.google_coverage) {
            $inspection[$row.url] = $row
        }
    }
}

$joined = foreach ($row in (Import-Csv -LiteralPath $CoverageCsv)) {
    $metrics = $null
    $result = $null
    $hasPerformance = $performance.TryGetValue($row.url, [ref]$metrics)
    $hasInspection = $inspection.TryGetValue($row.url, [ref]$result)
    $performanceStatus = if (!$hasPerformance) { 'No matching row' }
        elseif ([double]$metrics.impressions -gt 0) { 'Has impressions' }
        else { 'Zero impressions' }
    $scope = if ($row.sitemap_source -or $row.spider_content_type -match 'text/html|application/xhtml' -or $hasInspection) { 'Page or sitemap entry' } else { 'Resource or unknown content type' }
    $row | Select-Object *, @{n='scope';e={$scope}},
        @{n='inspection_status';e={if ($hasInspection) {'Returned'} else {'No successful result'}}},
        @{n='google_coverage';e={if ($hasInspection) {$result.coverageState ?? $result.google_coverage}}},
        @{n='google_verdict';e={$result.verdict ?? $result.google_verdict}},
        @{n='google_canonical';e={$result.googleCanonical ?? $result.google_canonical}},
        @{n='google_last_crawl';e={$result.lastCrawlTime ?? $result.google_last_crawl}},
        @{n='performance_status';e={$performanceStatus}},
        @{n='clicks';e={$metrics.clicks}}, @{n='impressions';e={$metrics.impressions}},
        @{n='ctr';e={$metrics.ctr}}, @{n='avg_position';e={$metrics.avg_position}}
}

New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$joined | Export-Csv (Join-Path $OutputDirectory 'gsc-url-cross-reference.csv') -NoTypeInformation -Encoding utf8
$lines = @('# Search Console and crawl comparison', '',
    "Property: $Property", "Finalized Web performance: $($StartDate.ToString('yyyy-MM-dd')) to $($EndDate.ToString('yyyy-MM-dd')).",
    'Matches use exact URLs. Indexation comes from URL Inspection. A missing performance row is reported separately from explicit zero impressions. Property-wide indexing totals and examples are outside this comparison.', '',
    '| Scope | Discovery | Google coverage | URLs | With impressions | Zero impressions | No performance row |',
    '|---|---|---|---:|---:|---:|---:|')
foreach ($group in ($joined | Group-Object scope,coverage,google_coverage | Sort-Object Name)) {
    $first = $group.Group[0]
    $coverage = $first.google_coverage ?? 'No successful inspection'
    $positive = @($group.Group | Where-Object performance_status -eq 'Has impressions').Count
    $zero = @($group.Group | Where-Object performance_status -eq 'Zero impressions').Count
    $missing = @($group.Group | Where-Object performance_status -eq 'No matching row').Count
    $lines += "| $($first.scope) | $($first.coverage) | $coverage | $($group.Count) | $positive | $zero | $missing |"
}
$lines += @('', 'Review priority service pages without successful indexation and reconcile HTTP, robots, canonical, and rendering evidence before assigning fixes.')
$lines | Set-Content (Join-Path $OutputDirectory 'gsc-indexation-summary.md') -Encoding utf8
