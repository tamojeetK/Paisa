import fs from 'node:fs';
// usage: node tests/test_logic.mjs [path/to/index.html]
const html = fs.readFileSync(process.argv[2] || new URL('../index.html', import.meta.url), 'utf8');
const code = html.split('// <logic>')[1].split('// </logic>')[0];
const L = new Function(code + '\nreturn L;')();
let fails = 0, n = 0;
const eq = (got, want, msg) => { n++; const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) { fails++; console.log('FAIL', msg, '\n   got ', JSON.stringify(got), '\n   want', JSON.stringify(want)); } };

// money
eq(L.parsePaise('1,500'), 150000, 'parse 1,500');
eq(L.parsePaise('1500.5'), 150050, 'parse one decimal');
eq(L.parsePaise('₹ 2,000.00'), 200000, 'parse rupee sign');
eq(L.parsePaise('Rs. 349.5'), 34950, 'parse Rs. prefix');
eq(L.parsePaise('INR 60,000'), 6000000, 'parse INR prefix');
eq(L.parsePaise('0'), 0, 'parse zero');
for (const bad of ['', 'abc', '1.234', '-5', '1,2,3.4.5', null]) eq(L.parsePaise(bad), null, 'reject ' + JSON.stringify(bad));
const vec = [[0, '₹0.00'], [5, '₹0.05'], [100000, '₹1,000.00'], [12345678, '₹1,23,456.78'], [1000000000, '₹1,00,00,000.00'], [-150000, '-₹1,500.00']];
for (const [p, s] of vec) eq(L.inr(p, 'exact'), s, 'exact ' + p);
eq(L.inr(2400000), '₹24,000', 'auto whole');
eq(L.inr(34950), '₹349.50', 'auto paise');
eq(L.inr(40099, 'whole'), '₹400', 'whole floors');
eq(L.plain(2400000), '24,000', 'plain');

// dates in IST
eq(L.todayIST(new Date('2026-12-01T18:29:59Z')), '2026-12-01', 'IST just before midnight');
eq(L.todayIST(new Date('2026-12-01T18:30:00Z')), '2026-12-02', 'IST midnight');
eq(L.todayIST(new Date('2026-12-31T19:00:00Z')), '2027-01-01', 'IST new year');
eq([L.daysIn('2026-12'), L.daysIn('2027-02'), L.daysIn('2028-02')], [31, 28, 29], 'days in month');
eq([L.addMonths('2026-12', 1), L.addMonths('2026-01', -1), L.addMonths('2026-11', 14)], ['2027-01', '2025-12', '2028-01'], 'addMonths');
eq(L.fmtDate('2026-12-02'), '02 Dec 2026', 'DD MMM YYYY');
eq(L.fmtDate('2026-09-05'), '05 Sep 2026', 'Sep not Sept');
eq(L.monthName('2026-12'), 'December 2026', 'month name');

// reference plan: salary, bills and savings are made-up examples
const plan = (extra = {}) => L.normalize({
  month: '2026-12', salaryPaise: null, salaryReceived: true,
  commitments: [
    { id: 'rent', name: 'Rent', amountPaise: 1800000, done: true },
    { id: 'phone', name: 'Phone EMI', amountPaise: 300000, done: true },
    { id: 'laptop', name: 'Laptop EMI', amountPaise: 250000, done: true },
    { id: 'internet', name: 'Internet', amountPaise: 100000, done: true },
  ],
  savings: { amountPaise: 800000, transferred: true },
  categories: [['protein', 'Protein', 250000], ['milk', 'Milk', 120000], ['bread', 'Bread', 30000], ['chicken', 'Chicken', 200000], ['eggs', 'Eggs', 100000], ['food', 'Food', 300000], ['grocery', 'Grocery', 100000], ['fare', 'Fare', 100000]].map(([id, name, limitPaise]) => ({ id, name, limitPaise })),
  ...extra,
}, '2026-12');
const sp = (amountPaise, categoryId, kind = 'need', date = '2026-12-02') => ({ id: 's' + Math.random().toString(36).slice(2, 7), date, amountPaise, categoryId, kind, note: '', createdAt: 1 });

let m = plan();
let t = L.totals(m, '2026-12-02');
eq([t.C, t.S, t.F], [2450000, 800000, 1200000], 'bills 24,500, savings 8,000, own expenses 12,000');
eq(m.categories.at(-1).id, 'other', 'Other category added last');
eq([t.known, t.B, t.room, t.daysLeft, t.perDay], [false, null, 1200000, 30, 40000], 'no salary: 12,000 left, 30 days, 400/day');
eq(L.checklist(m, t).filter(i => i.done).length + '/' + L.checklist(m, t).length, '6/9', 'checklist 6 of 9 from reference');

m = plan({ salaryPaise: 4800000 });
t = L.totals(m, '2026-12-02');
eq(t.B, 350000, 'salary 48,000 leaves a 3,500 buffer');
eq(L.checklist(m, t).find(i => i.key === 'buffer').label, '₹3,500 buffer preserved', 'buffer checklist label');

const v = (mm, A, cat, kind, today = '2026-12-02') => { const r = L.verdict(mm, today, { amountPaise: A, categoryId: cat, kind }); return r && [r.key, r.level, r.title]; };
eq(v(m, 50000, 'food', 'need'), ['fits', 'go', 'Go ahead'], '500 food need fits');
eq(v(m, 149900, 'other', 'wish'), ['borrow-wish', 'care', 'Think twice'], 'headphones wish in Other: think twice');
eq(v(m, 149900, 'other', 'need'), ['borrow-need', 'go', 'Go ahead'], 'headphones need: borrow');
eq(L.verdict(m, '2026-12-02', { amountPaise: 149900, categoryId: 'other', kind: 'wish' }).perDayAfter, 35000, 'per day after headphones = 350');
eq(v(m, 0, 'food', 'need'), null, 'no amount, no verdict');

let m2 = plan({ salaryPaise: 4800000, spends: [sp(1100000, 'food')] });
eq(v(m2, 200000, 'food', 'need'), ['buffer', 'care', "Only if it can't wait"], 'past budget, need: buffer');
eq(L.verdict(m2, '2026-12-02', { amountPaise: 200000, categoryId: 'food', kind: 'need' }).fromBuffer, 100000, 'takes 1,000 from buffer');
eq(v(m2, 200000, 'food', 'wish'), ['wait', 'stop', 'Wait till 01 Jan 2027'], 'past budget, wish: wait');
eq(v(m2, 600000, 'food', 'need'), ['savings', 'stop', 'Not this month'], 'beyond buffer: savings at risk');
eq(L.verdict(m2, '2026-12-02', { amountPaise: 600000, categoryId: 'food', kind: 'need' }).fromSavings, 150000, '1,500 would come from savings');

let m3 = plan({ spends: [sp(1100000, 'food')] });
eq(v(m3, 200000, 'food', 'need'), ['unknown', 'care', "Only if it can't wait"], 'no salary: unknown buffer');

let m4 = plan({ salaryPaise: 4000000 });
t = L.totals(m4, '2026-12-02');
eq([t.B, t.flexCap], [-450000, 750000], 'over-planned salary funds only 7,500');
eq(v(m4, 800000, 'food', 'need'), ['savings', 'stop', 'Not this month'], 'over-planned: savings at risk sooner');

// overspend accounting
let m5 = plan({ salaryPaise: 4800000, spends: [sp(1300000, 'food'), sp(50000, 'milk', 'wish')] });
t = L.totals(m5, '2026-12-20');
eq([t.E, t.bufferUsed, t.savingsHit, t.room, t.pace], [1350000, 150000, 0, 0, 'over'], 'overspend uses buffer first');
eq([t.needs, t.wishes], [1300000, 50000], 'needs vs wishes');

// rollover
const prev = plan({ salaryPaise: 4800000, spends: [sp(50000, 'food')], wait: [{ id: 'w1', note: 'Headphones', amountPaise: 149900, categoryId: 'other', addedOn: '2026-12-10' }], tracked: true, reviewed: true });
prev.commitments[2].untilMonth = '2026-12';
const nm = L.rollover(prev, '2027-01');
eq([nm.month, nm.spends.length, nm.wait.length, nm.salaryReceived, nm.tracked, nm.reviewed, nm.savings.transferred], ['2027-01', 0, 1, false, false, false, false], 'rollover resets the month');
eq(nm.commitments.map(c => [c.name, c.done]), [['Rent', false], ['Phone EMI', false], ['Internet', false]], 'Laptop EMI ended in Dec and is dropped');
eq(nm.categories.length, prev.categories.length, 'categories carried');

// normalize hostile input
const junk = L.normalize({ month: 'x', salaryPaise: -5, commitments: [{ name: '<b>x</b>', amountPaise: 1.5 }], categories: 'nope', spends: [{ date: 'bad', amountPaise: 5 }, { date: '2026-12-03', amountPaise: 100, categoryId: 'ghost', kind: 'x' }], wait: [{ amountPaise: -1 }] }, '2026-12');
eq([junk.month, junk.salaryPaise, junk.commitments[0].amountPaise, junk.categories.map(c => c.id), junk.spends.length, junk.spends[0].categoryId, junk.spends[0].kind, junk.wait.length], ['2026-12', null, 0, ['other'], 1, 'other', 'need', 0], 'normalize cleans bad data');
const st = L.starter('2026-12');
eq([st.commitments.length, st.categories.map(c => c.name)], [1, ['Groceries', 'Food', 'Travel', 'Other']], 'starter plan');

// status follows the crunch: money left per day against the planned 387 a day (12,000 over 31 days)
const stat = (spent, today, extra = {}) => { const tt = L.totals(plan({ spends: spent ? [sp(spent, 'food', 'need', '2026-12-01')] : [], ...extra }), today); return [tt.status, tt.dayRatio == null ? null : Math.round(tt.dayRatio * 1000) / 1000]; };
eq(stat(0, '2026-12-02'), ['ok', 1.033], 'nothing spent: ok');
eq(stat(155000, '2026-12-05'), ['ok', 1], 'spending to plan: ok');
eq(stat(341000, '2026-12-05'), ['tight', 0.822], '3,410 by day 5: 318 a day, getting tight');
eq(stat(600000, '2026-12-05'), ['low', 0.574], '6,000 by day 5: 222 a day, running low');
eq(stat(1000000, '2026-12-25'), ['tight', 0.738], '10,000 by day 25: tight');
eq(stat(1050000, '2026-12-25'), ['low', 0.554], '10,500 by day 25: low');
eq(stat(800000, '2026-12-20'), ['ok', 0.861], 'a little ahead late in the month stays ok');
eq(stat(1300000, '2026-12-10'), ['over', 0], 'past the plan: over');
eq(stat(1100000, '2027-01-03'), ['ok', null], 'a finished month within plan: ok');
eq(L.totals(L.starter('2026-12'), '2026-12-02').status, 'none', 'no limits yet: none');
eq(stat(0, '2026-12-02', { salaryPaise: 3250000 }), ['low', null], 'salary only covers bills and savings: low');

// review
const rv = L.review(m5);
eq(rv.rows.find(r => r.name === 'Food').diff, -1000000, 'review shows Food 10,000 over');

// no category limits: salary minus bills and savings is the month's spending money
const simple = (extra = {}) => L.normalize({
  month: '2026-12', salaryPaise: 5000000,
  commitments: [{ id: 'rent', name: 'Rent', amountPaise: 2350000 }, { id: 'e1', name: 'EMI one', amountPaise: 450000 }, { id: 'e2', name: 'EMI two', amountPaise: 150000 }],
  savings: { amountPaise: 1000000 },
  categories: [{ id: 'food', name: 'Food', limitPaise: 0 }, { id: 'travel', name: 'Travel', limitPaise: 0 }],
  ...extra,
}, '2026-12');
let s1 = L.totals(simple(), '2026-12-16');
eq([s1.auto, s1.P, s1.flexCap, s1.B, s1.left], [true, 1050000, 1050000, 0, 1050000], '50,000 salary less 29,500 bills and 10,000 savings leaves 10,500 to spend, no buffer');
eq([s1.daysLeft, s1.perDay, s1.status], [16, 65600, 'ok'], 'from 16 Dec: ₹656 a day, on track');
eq(L.verdict(simple(), '2026-12-16', { amountPaise: 200000, categoryId: 'food', kind: 'wish' }).line, 'It fits, with ₹8,500 left for the month.', 'one pot: a ₹2,000 wish fits');
eq(L.verdict(simple(), '2026-12-16', { amountPaise: 1200000, categoryId: 'food', kind: 'wish' }).key, 'wait', 'one pot: a ₹12,000 wish waits');
eq(L.verdict(simple(), '2026-12-16', { amountPaise: 1200000, categoryId: 'food', kind: 'need' }).key, 'savings', 'one pot: a ₹12,000 need would touch savings');
s1 = L.totals(simple({ spends: [{ id: 'x', date: '2026-12-16', amountPaise: 700000, categoryId: 'food', kind: 'need' }] }), '2026-12-16');
eq([s1.left, s1.status], [350000, 'tight'], 'spending 7,000 of 10,500 by day 16: ₹218 a day against ₹338 planned is getting tight');
s1 = L.totals(simple({ salaryPaise: 3000000 }), '2026-12-16');
eq([s1.P, s1.B, s1.status], [0, -950000, 'over'], 'salary below bills and savings: nothing to spend, 9,500 short');
s1 = L.totals(simple({ salaryPaise: null }), '2026-12-16');
eq([s1.auto, s1.P, s1.status], [false, 0, 'none'], 'no salary and no limits: nothing planned yet');
eq(L.checklist(simple(), L.totals(simple(), '2026-12-16')).find(i => i.key === 'buffer').sub, 'Set category limits to keep one', 'checklist says how to get a buffer');

console.log(`${n - fails}/${n} checks passed`);
process.exit(fails ? 1 : 0);
