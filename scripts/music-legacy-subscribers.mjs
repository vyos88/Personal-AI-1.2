#!/usr/bin/env node
/**
 * Lists who still pays the music bridge's old Stripe plan, so they can be
 * moved to an Alpha plan. Read-only: it reads the bridge's accounts file and
 * prints. It changes nothing, contacts nobody, and never calls Stripe.
 *
 *   node scripts/music-legacy-subscribers.mjs [accounts.json] [--json]
 *
 * The file defaults to ALPHA_MUSIC_BILLING_STORE, else
 * billing/music-accounts.json in the current folder (as the bridge does).
 *
 * The bridge keeps each of these on unlimited tracks until their paid period
 * ends (src/bridge/billing.js, legacyPaid). What happens next is the owner's
 * call, made in the Stripe Dashboard: let them run to the end of the period
 * and cancel at period end, or refund. Nothing here does either.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { legacyPaid } from '../src/bridge/billing.js';

const args = process.argv.slice(2);
const asJson = args.includes('--json');
const path = args.find((arg) => !arg.startsWith('--'))
  ?? process.env.ALPHA_MUSIC_BILLING_STORE
  ?? join(process.cwd(), 'billing', 'music-accounts.json');

let store;
try {
  store = JSON.parse(readFileSync(path, 'utf8'));
} catch (error) {
  console.error(`could not read ${path}: ${error.message}`);
  process.exit(1);
}

const nowMs = Date.now();
const rows = Object.entries(store.accounts ?? {})
  .filter(([, entry]) => entry?.subscription)
  .map(([account, entry]) => ({
    account,
    customer: entry.customerId ?? null,
    subscription: entry.subscription.id ?? null,
    status: entry.subscription.status ?? null,
    periodEnd: Number.isFinite(entry.subscription.currentPeriodEnd)
      ? new Date(entry.subscription.currentPeriodEnd * 1000).toISOString() : null,
    cancelAtPeriodEnd: Boolean(entry.subscription.cancelAtPeriodEnd),
    stillPro: legacyPaid(entry, nowMs),
  }))
  .sort((a, b) => Number(b.stillPro) - Number(a.stillPro) || String(a.periodEnd).localeCompare(String(b.periodEnd)));

if (asJson) {
  console.log(JSON.stringify({ file: path, at: new Date(nowMs).toISOString(), subscribers: rows }, null, 2));
} else {
  const live = rows.filter((row) => row.stillPro);
  console.log(`${path}: ${rows.length} account(s) ever subscribed through the bridge, ${live.length} still paid up.`);
  for (const row of rows) {
    console.log(`${row.stillPro ? 'PAID ' : 'ended'}  ${row.customer ?? '-'}  ${row.subscription ?? '-'}  ${row.status}`
      + `  until ${row.periodEnd ?? 'unknown'}${row.cancelAtPeriodEnd ? '  (cancels at period end)' : ''}`);
  }
  if (live.length) console.log('Each keeps unlimited tracks until "until". Moving them to Alpha plans is the owner\'s decision.');
}
