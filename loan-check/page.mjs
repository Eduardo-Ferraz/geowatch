// Runs the functions of the page itself on the loans that loan_check.py invents. node page.mjs <installments.js> < loans.json
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const page = await import(pathToFileURL(process.argv[2]).href);
const out = JSON.parse(readFileSync(0, "utf8")).map((form) => {
  const loan = page.readLoan(form);
  return loan.error ? loan : { ...page.loanCost(loan.principal, loan.paid, loan.due), flows: [...loan.paid, ...loan.due].length };
});
console.log(JSON.stringify({ out, saved: [1, 6, 7, 12, 13, 24, 25, 60].map((n) => page.saved(155, n, 0.1365)) }));
