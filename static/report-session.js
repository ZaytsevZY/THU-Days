// Keep only the latest successful query in this tab.
const reportSession = {
  key: "thu-dining-report",
  read() {
    try {
      const report = JSON.parse(sessionStorage.getItem(this.key));
      return Array.isArray(report?.groups) && Number.isInteger(report.count)
        ? report
        : null;
    } catch {
      return null;
    }
  },
  save(report) {
    sessionStorage.setItem(this.key, JSON.stringify(report));
  },
};
