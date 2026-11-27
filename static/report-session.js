// Each tab keeps the latest successful report for each service.
const reportSession = {
  key(module) {
    return module === "library" ? "thu-library-report" : "thu-dining-report";
  },
  read(module = "dining") {
    try {
      const report = JSON.parse(sessionStorage.getItem(this.key(module)));
      const valid =
        module === "library"
          ? Array.isArray(report?.rows)
          : Array.isArray(report?.groups) && Number.isInteger(report.count);
      return valid ? report : null;
    } catch {
      return null;
    }
  },
  save(report, module, student) {
    if (student !== sessionStorage.getItem("thu-report-owner")) {
      for (const service of ["library", "dining"])
        sessionStorage.removeItem(this.key(service));
    }
    sessionStorage.setItem(this.key(module), JSON.stringify(report));
    sessionStorage.setItem("thu-report-owner", student);
  },
};
