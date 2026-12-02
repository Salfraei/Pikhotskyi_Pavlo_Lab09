-- Run these in sqlite3/SQLiteStudio against data/experiments.sqlite3.
-- Parameters in Python are bound with ? placeholders (see dbapi.py).
SELECT e.id, e.name, r.name AS researcher, e.parameter, e.result, e.date
FROM experiments AS e JOIN researchers AS r ON r.id = e.researcher_id
ORDER BY e.date ASC, e.id ASC;

SELECT COUNT(*) AS count, AVG(result) AS average_result,
       MIN(result) AS minimum_result, MAX(result) AS maximum_result
FROM experiments;

SELECT r.name, COUNT(e.id) AS count, AVG(e.result) AS mean_result
FROM researchers AS r
LEFT JOIN experiments AS e ON e.researcher_id = r.id
GROUP BY r.id, r.name
ORDER BY r.name;

-- The application uses a bound parameter for the name:
-- SELECT ... WHERE r.name = ?; parameters=('Олена Коваль',)
