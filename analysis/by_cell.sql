SELECT cell, count(*) AS attempts,
       sum(status != 'ok') AS failures,
       sum(verified) AS verified,
       sum(verified)*1.0/nullif(sum(answerable),0) AS verified_rate,
       sum(abstained) AS correct_abstentions,
       sum(elapsed_s) AS wall_seconds
FROM results GROUP BY cell ORDER BY cell;
