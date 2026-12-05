/* Source-extracted native callback regression. Node built-ins only.
 * DOM containment and API promises are controlled fixtures; no browser, DB,
 * network, quote computation or authentication is emulated as acceptance.
 */
import fs from 'node:fs';
import vm from 'node:vm';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';

const [baselinePath, candidatePath, outputPath] = process.argv.slice(2);
assert(baselinePath && candidatePath && outputPath, 'Three explicit file arguments required');
const sha = data => crypto.createHash('sha256').update(data).digest('hex');
const baseline = fs.readFileSync(baselinePath, 'utf8');
const candidate = fs.readFileSync(candidatePath, 'utf8');
assert.equal(sha(baseline), 'd10893b77bbbd8fd70d74b337add05e03c75f00e55d47226512df47f15bf5549');
const oldExpression = "toast('Товар в корзине');paintProd();";
const newExpression = "toast('Товар в корзине');if(main.contains(b))paintProd();";
assert.equal(candidate, baseline.replace(oldExpression, newExpression));

function exactBetween(source, start, end) {
  const first = source.indexOf(start), last = source.indexOf(end, first + start.length);
  assert(first >= 0 && last > first, 'Pinned extraction boundaries');
  assert.equal(source.indexOf(start, first + start.length), -1, 'Unique native function');
  return source.slice(first, last);
}
function nativeProgram(source) {
  const pieces = [
    exactBetween(source, 'function refreshCart(){', 'function mergeGuestCart(){'),
    exactBetween(source, 'function paintProd(){', 'function skelRows(){'),
    exactBetween(source, 'function skelRows(){', 'function variantsHtml(p){'),
    exactBetween(source, 'function vCart(){', 'function guestCart(){'),
    exactBetween(source, 'function quote(){', 'function groupHtml(g){'),
    exactBetween(source, 'ACT.toCart=function(b){', 'ACT.buyNow=function(b){'),
  ];
  return {code: pieces.join('\n'), extracted_sha256: pieces.map(sha)};
}
const turn = () => new Promise(resolve => setImmediate(resolve));
let activeErrors = null;
const rejection = error => {
  assert(activeErrors, 'Unhandled rejection outside controlled scenario');
  activeErrors.push({name: error?.name === 'TypeError' ? 'TypeError' : 'OTHER_ERROR',
    category: String(error?.message || '').includes('Cannot set properties of null')
      ? 'NULL_PROPERTY_SET' : 'UNCLASSIFIED'});
};
process.on('unhandledRejection', rejection);

function harness(source) {
  const events = [], pending = new Map(), errors = [];
  const state = {view: 'product', originalButtonPresent: true, cartContainer: false,
    orderControl: false, productPaints: 0, quotePaints: 0, toastCount: 0, askCount: 0};
  const button = {setAttribute() {}, classList: {toggle() {}}};
  const productBox = {querySelector() { return null; }}; // toCart is not add or an existing stepper.
  const coBox = {};
  Object.defineProperty(coBox, 'innerHTML', {set(html) {
    state.quotePaints++;
    state.orderControl = html.includes('data-act="order"');
    events.push('native:paintCo:cart');
  }});
  const main = {
    contains(node) {return node === button && state.originalButtonPresent;},
    querySelector(selector) {return selector === '[data-co]' && state.cartContainer ? coBox : null;},
  };
  Object.defineProperty(main, 'innerHTML', {set(html) {
    state.originalButtonPresent = false;
    state.cartContainer = html.includes('data-co');
    state.orderControl = false;
    state.view = state.cartContainer ? 'cart' : 'product';
    events.push('native:main:' + state.view);
  }});
  const root = {classList: {add() {}}, querySelectorAll() {
    return state.view === 'product' ? [productBox] : [];
  }};
  function request(method, action) {
    events.push(method + ':' + action);
    let resolve;
    const promise = new Promise(done => {resolve = done;});
    const list = pending.get(action) || [];
    list.push(resolve); pending.set(action, list);
    return promise;
  }
  const S = {me: {auth: true}, prod: {id: 32055, title: 'Synthetic unit item',
    crumbs: [], gallery: [], similar: [], seller: {id: 32001}}, cartQty: {}, cartN: 0};
  const empty = () => '', id = value => String(value ?? '');
  const context = vm.createContext({ACT: {}, S, main, root, K: {cmp: 'cmp', city: 'city'},
    CFG: {base: '/market/'}, V: {store: empty, num: id, pl: empty, q: empty},
    post: action => request('POST', action), get: action => request('GET', action),
    pid: value => Number(value) || 0, jget: (_key, fallback) => fallback,
    sync: action => events.push('native:sync:' + action), badges: () => events.push('native:badges'),
    busy: (_button, on) => events.push('native:busy:' + on),
    needVar: () => ({id: 32055, stock: 5, price: 1599}),
    curVar: () => ({id: 32055, stock: 5, price: 1599}),
    toast: () => {state.toastCount++; events.push('native:toast');},
    ask: () => {state.askCount++; events.push('native:ask');},
    E: id, I: id, IC: empty, a: empty, link: id, rub: id,
    variantsHtml: empty, buyHtml: empty, brandRow: empty, brandAttrs: () => [], grid: empty,
    sellerButtons() {}, loadReviews() {}, loadQa() {},
    groupHtml: () => '<div class="synthetic-unit-group"></div>',
    errBox: () => '<div class="synthetic-unit-error"></div>',
  });
  const extracted = nativeProgram(source);
  vm.runInContext(extracted.code, context, {filename: 'native-source-extract.js'});
  const nativePaintProd = context.paintProd;
  context.paintProd = () => {state.productPaints++; events.push('native:paintProd'); nativePaintProd();};
  function respond(action, value) {
    const list = pending.get(action);
    assert(list?.length, 'Requested native action exists: ' + action);
    events.push('response:' + action);
    list.shift()(value);
  }
  return {context, state, events, errors, respond, button, extracted};
}
const cart = {ok: true, data: {groups: [{cid: 32001, items: [{pid: 32055, qty: 1, on: true, stock: 5}]}]}};
const quote = {ok: true, data: {...cart.data, stage: 2, totals: {n: 1, items_full: 1599,
  disc: 0, promo: 0, delivery: 0, total: 1599}, receiver: {name: ''}}};

async function fastNavigation(source) {
  const h = harness(source); activeErrors = h.errors;
  h.context.ACT.toCart(h.button); // Actual extracted handler; no readiness wait.
  h.context.S.view = 'cart';
  h.context.vCart();             // Native view writer detaches the originating button.
  await turn();
  h.respond('cart-set', {ok: true, data: {qty: 1}}); await turn();
  h.respond('cart', structuredClone(cart)); await turn();
  h.respond('cart-count', {ok: true, data: {qty: {'32055': 1}, n: 1}}); await turn();
  h.respond('quote', structuredClone(quote)); await turn(); await turn();
  activeErrors = null;
  return {state: h.state, errors: h.errors, events: h.events, extracted_sha256: h.extracted.extracted_sha256};
}
async function unchangedView(source, success) {
  const h = harness(source); activeErrors = h.errors;
  h.context.S.view = 'prod'; h.context.ACT.toCart(h.button);
  h.respond('cart-set', success ? {ok: true, data: {qty: 1}} : {ok: false, status: 409}); await turn();
  if (success) {
    h.respond('cart-count', {ok: true, data: {qty: {'32055': 1}, n: 1}}); await turn();
  }
  await turn(); activeErrors = null;
  return {state: h.state, errors: h.errors, events: h.events};
}

try {
  const before = await fastNavigation(baseline), after = await fastNavigation(candidate);
  assert.equal(before.state.productPaints, 1);
  assert.equal(before.state.cartContainer, false);
  assert.equal(before.state.orderControl, false);
  assert.deepEqual(before.errors, [{name: 'TypeError', category: 'NULL_PROPERTY_SET'}]);
  assert.equal(after.state.productPaints, 0);
  assert.equal(after.state.cartContainer, true);
  assert.equal(after.state.orderControl, true);
  assert.equal(after.state.quotePaints, 1);
  assert.deepEqual(after.errors, []);
  const normalBefore = await unchangedView(baseline, true), normalAfter = await unchangedView(candidate, true);
  assert.equal(normalBefore.state.productPaints, 1);
  assert.deepEqual(normalAfter, normalBefore);
  const failedBefore = await unchangedView(baseline, false), failedAfter = await unchangedView(candidate, false);
  assert.equal(failedBefore.state.productPaints, 0);
  assert.equal(failedBefore.state.askCount, 1);
  assert.deepEqual(failedAfter, failedBefore);
  const report = {schema: 'viksale.qa748.native-race-deferred-unit/v1',
    status: 'PASS_CONTROLLED_NATIVE_HANDLER_REGRESSION',
    at_utc: new Date().toISOString(), runtime: {node: process.version, platform: process.platform,
      software_installed: false, packages_imported: ['node:fs', 'node:vm', 'node:crypto', 'node:assert/strict']},
    baseline_sha256: sha(baseline), candidate_sha256: sha(candidate),
    scope: 'Exact extracted native handlers, controlled deferred API promises, minimal DOM containment fixture',
    native_browser_click_acceptance: 'NOT_EXECUTED_BY_THIS_UNIT', database_used: false, network_requests: 0,
    synthetic_quote_payload_computed_by_app: false,
    deterministic_interleaving: {before, after},
    unchanged_product_view: {before: normalBefore, after: normalAfter, status: 'PASS_BEHAVIOR_IDENTICAL'},
    failed_cart_set: {before: failedBefore, after: failedAfter, status: 'PASS_NATIVE_ERROR_BEHAVIOR_IDENTICAL'},
    limits: ['No full DOM or browser event dispatch', 'No database/auth/quote calculation acceptance',
      'Real immediate clicks must still verify cart contents against a separate fresh synthetic database']};
  fs.writeFileSync(outputPath, JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify({status: report.status, baseline_sha256: report.baseline_sha256,
    candidate_sha256: report.candidate_sha256, regression: 'before TypeError; after cart controls; normal/error controls unchanged'}));
} finally {
  process.removeListener('unhandledRejection', rejection);
}
