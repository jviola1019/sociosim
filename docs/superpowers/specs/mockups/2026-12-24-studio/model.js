// Pure sums behind the mockup: inputs in, numbers out. `node model.js` runs its self-check.

// The real run: examples/scenario_trail_shoe.json, seed 42, 300 simulated people.
const BASE = {click: .76, buy: 5, views: 620000, clicks: 3917.073242, sales: 3917.073242 * .05, spend: 4999.23, normal: 160, price: 129, people: 50000};

// Halving either rate halves clicks or sales exactly (checked with extra runs), so
// "what if" needs no new run.
function adResult(click, buy, cost) {
  const clicks = BASE.clicks * click / BASE.click, sales = BASE.sales * (click / BASE.click) * (buy / BASE.buy);
  return {clicks, sales, value: sales * BASE.price, back: sales * BASE.price / BASE.spend,
          kept: sales * (BASE.price - cost) - BASE.spend, each: sales ? BASE.spend / sales : Infinity};
}
// The purchase rate at which the ads just pay for themselves, for a given click rate.
const breakEvenBuy = (click, cost) => BASE.spend / ((BASE.price - cost) * BASE.clicks / BASE.click * click / 100);

// People needed for a real test: two shares, 95% certainty, 80% chance of seeing the change.
function peopleNeeded(base, lift, kept) {
  const d = base * lift, p1 = base + d;
  return 7.849 * (p1 * (1 - p1) / (1 - kept) + base * (1 - base) / kept) / (d * d);
}
function smallestLift(base, kept, people) {
  let lo = .001, hi = 50;
  for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; peopleNeeded(base, m, kept) > people ? lo = m : hi = m; }
  return hi;
}

// Sample audience model, one step a month. Placeholder rates; plan 5 replaces them.
const PLANS = {once: [1, 0], monthly: [1, 1], heavy: [4, 4]};
function project(months, plan, scale = 1, weekly = 40) {
  let unreached = 48167, aware = 0, customers = 0, lapsed = 0, left = 0, tired = 1;
  const rows = [];
  for (let m = 0; m < months; m++) {
    const times = PLANS[plan][m ? 1 : 0], reach = 1 - Math.exp(-1.42 * times);
    const hear = unreached * Math.min(.95, reach + .032 * customers / 48167 * 12);
    unreached -= hear; aware += hear;
    const fromAds = BASE.sales * scale * reach / .758 * tired, normal = weekly * 52 / 12;
    const buyers = Math.min(aware * .9, (fromAds + normal) * .9);
    aware -= buyers; customers += buyers;
    const lapse = customers * .08, back = lapsed * .02, forget = aware * .2;
    customers += back - lapse; lapsed += lapse - back; aware -= forget; unreached += forget;
    const quit = .004 + (times > 2 ? .03 : 0);
    left += (unreached + aware + customers + lapsed) * quit;
    unreached *= 1 - quit; aware *= 1 - quit; customers *= 1 - quit; lapsed *= 1 - quit;
    tired *= times > 2 ? .86 : times ? .985 : 1;
    rows.push({unreached, aware, customers, lapsed, left, orders: fromAds + normal, fromAds, spend: BASE.spend * times});
  }
  return rows;
}

// Linked statements in whole currency units. Every total is the sum of rounded lines.
const MONEY = {price: 129, cost: 54, returns: 15.8, feeShare: 2.9, feeFixed: .3, ship: 9, stockWeeks: 6,
               weekly: 40, cash: 20000, startup: 8000, overhead: 7500, customerDays: 0, supplierDays: 30, loan: 0, loanRate: 8, loanMonths: 36, tax: 0};
function statements(input, months, plan, scale = 1) {
  const i = {...MONEY, ...input}, R = Math.round, out = [];
  let cash = 0, stock = 0, owed = 0, owing = 0, loan = 0, kept = 0;
  project(months, plan, scale, i.weekly).forEach((p, m) => {
    const r = {};
    r.sales = R(p.orders * i.price); r.returns = -R(p.orders * i.price * i.returns / 100);
    r.net = r.sales + r.returns;
    r.goods = -R(p.orders * (1 - i.returns / 100) * i.cost); r.gross = r.net + r.goods;
    r.ship = -R(p.orders * i.ship); r.fees = -R(p.orders * (i.price * i.feeShare / 100 + i.feeFixed));
    r.before = r.gross + r.ship + r.fees; r.ads = -R(p.spend); r.after = r.before + r.ads;
    r.startup = m ? 0 : -i.startup; r.overhead = -i.overhead; r.interest = -R((m ? loan : i.loan) * i.loanRate / 1200);
    const profit = r.after + r.startup + r.overhead + r.interest;
    r.tax = -R(Math.max(0, profit) * i.tax / 100); r.profit = profit + r.tax;

    const hold = R(p.orders * (1 - i.returns / 100) * i.cost * i.stockWeeks * 12 / 52), buy = Math.max(0, hold - stock - r.goods);
    const owedNow = R(r.net * Math.min(30, i.customerDays) / 30), owingNow = R(buy * Math.min(30, i.supplierDays) / 30);
    r.fromCustomers = r.net + owed - owedNow; r.toSuppliers = -(buy + owing - owingNow);
    r.running = r.ship + r.fees + r.ads + r.startup + r.overhead + r.interest + r.tax;
    r.operating = r.fromCustomers + r.toSuppliers + r.running;
    r.owner = m ? 0 : i.cash; r.borrowed = m ? 0 : i.loan;
    r.repaid = i.loan && m < i.loanMonths ? -(m === i.loanMonths - 1 ? loan : R(i.loan / i.loanMonths)) : 0;
    r.financing = r.owner + r.borrowed + r.repaid;
    r.change = r.operating + r.financing; r.opening = cash;
    cash += r.change; stock += buy + r.goods; owed = owedNow; owing = owingNow; loan += r.borrowed + r.repaid; kept += r.profit;
    Object.assign(r, {cash, stock, owed, assets: cash + stock + owed, owing, loan, liabilities: owing + loan, funding: i.cash, kept,
                      equity: i.cash + kept, both: owing + loan + i.cash + kept, orders: p.orders, fromAds: p.fromAds});
    out.push(r);
  });
  return out;
}
const perOrder = i => i.price * (1 - i.returns / 100) - i.cost * (1 - i.returns / 100) - i.ship - i.price * i.feeShare / 100 - i.feeFixed;

if (typeof module !== "undefined") {
  const ok = (c, m) => { if (!c) throw new Error(m); };
  let n = 0;
  for (const plan of Object.keys(PLANS)) for (const scale of [.3, 1, 2.1]) for (const more of [{}, {loan: 15000, tax: 21, customerDays: 14, supplierDays: 0}, {stockWeeks: 0, ship: 0, returns: 0, loan: 5001, loanMonths: 7}])
    statements(more, 60, plan, scale).forEach((r, m, all) => {
      ok(r.assets === r.both, `month ${m + 1} does not balance`); ok(r.opening === (m ? all[m - 1].cash : 0), "cash does not carry over"); n++;
    });
  ok(Math.abs(adResult(.76, breakEvenBuy(.76, 54), 54).kept) < 1e-6, "break-even");
  ok(Math.abs(adResult(.38, 5, 54).back * 2 - adResult(.76, 5, 54).back) < 1e-9, "scaling");
  for (const r of project(60, "heavy")) ok(Math.abs(r.unreached + r.aware + r.customers + r.lapsed + r.left - 48167) < 1e-6, "people lost");
  const y = statements({}, 12, "once"); console.log(n, "months balance; cash by month", y.map(r => r.cash).join(" "), "profit", y.map(r => r.profit).join(" "));
}
