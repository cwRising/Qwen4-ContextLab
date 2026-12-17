SELECT cell, language, depth, count(*) AS attempts,
       sum(verified) AS verified,
       avg(verified) AS verified_rate
FROM results WHERE answerable
GROUP BY cell,language,depth ORDER BY cell,language,depth;
