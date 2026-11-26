// CreditWatch EWS — Power Query (M) Star Schema Transformation Scripts
// Source: Exported CSV/Parquet datasets from powerbi/datasets/ or PostgreSQL

let
    Source = Csv.Document(File.Contents("powerbi/datasets/dim_borrowers.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"borrower_id", type text},
        {"company_name", type text},
        {"industry_id", Int64.Type},
        {"geography_id", Int64.Type},
        {"annual_turnover_inr", type number},
        {"internal_credit_rating", type text},
        {"external_credit_rating", type text}
    })
in
    TypedTable

// Dim_Date Generation (FY24 to FY26)
let
    StartDate = #date(2023, 4, 1),
    EndDate = #date(2026, 3, 31),
    DayCount = Duration.Days(EndDate - StartDate) + 1,
    DateList = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),
    TableFromList = Table.FromList(DateList, Splitter.SplitByNothing(), {"Date"}),
    AddYear = Table.AddColumn(TableFromList, "Year", each Date.Year([Date]), Int64.Type),
    AddMonth = Table.AddColumn(AddYear, "Month", each Date.Month([Date]), Int64.Type),
    AddFY = Table.AddColumn(AddMonth, "Financial_Year", each if [Month] >= 4 then "FY" & Text.End(Text.From([Year] + 1), 2) else "FY" & Text.End(Text.From([Year]), 2), type text)
in
    AddFY
