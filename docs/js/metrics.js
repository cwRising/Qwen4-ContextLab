function estimate(rate, hours, attempts, verified) {
  if (![rate, hours, attempts, verified].every(Number.isFinite) ||
    Math.min(rate, hours, verified) < 0 || attempts < 1 || verified > attempts ||
    !Number.isInteger(verified) || !Number.isInteger(attempts)) return null;
  const spend = rate * hours;
  return { spend, cost: verified ? spend / verified : null };
}
if (typeof module !== 'undefined') module.exports = estimate;
