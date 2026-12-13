-- Miami Storm Events x Property Crime (CY 2024)
-- Clean extraction queries compatible with MySQL / PostgreSQL / SQLite.

-- 1. Extract Miami-Dade County storm events from the national NOAA Storm Events table (~70,000 rows -> 44 Miami-Dade events)
SELECT
    EVENT_ID,
    EPISODE_ID,
    EVENT_TYPE,
    CZ_TYPE,
    CZ_NAME,
    BEGIN_DATE_TIME,
    END_DATE_TIME,
    CZ_TIMEZONE,
    DAMAGE_PROPERTY
FROM stormevents2024
WHERE STATE = 'FLORIDA'
  AND CZ_NAME LIKE '%MIAMI%'
ORDER BY BEGIN_DATE_TIME;

-- 2. Extract required columns from City of Miami Police Department calls for service (315,310 rows)
SELECT
    CFSNumber,
    CFSDate,
    IncidentType,
    "ZIP Code" AS zip_code,
    Neighborhood
FROM mpdcrimedata
WHERE CFSDate IS NOT NULL;

-- 3. Data quality audit: confirm zero duplicate call identifiers
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT CFSNumber) AS unique_calls,
    COUNT(*) - COUNT(DISTINCT CFSNumber) AS duplicate_calls
FROM mpdcrimedata;
