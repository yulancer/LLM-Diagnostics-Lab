SELECT
    CURRENT_DATE AS day,
    count(*) FILTER (WHERE "MeetingDate" = CURRENT_DATE) AS today,
    count(*) AS next_seven_days
FROM
    public."Meeting"
WHERE
    "MeetingDate" >= CURRENT_DATE AND "MeetingDate" < CURRENT_DATE + 7
LIMIT 1;
