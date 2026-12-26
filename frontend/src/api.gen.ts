// Written by scripts/build_types.py from the server's models. Do not edit.

export interface AdCampaign {
  product?: number;
  budget_minor: number;
  headline?: string | null;
  text?: string | null;
  button?: "shop" | "learn" | "sign_up" | "book" | "get_app" | null;
  budget_is?: "total" | "per_day";
  weeks?: number;
  market_cpm_minor?: number | null;
  max_cpm_minor?: number | null;
  click_rate?: number | null;
  click_rate_low?: number | null;
  click_rate_high?: number | null;
  purchase_rate?: number | null;
  purchase_rate_low?: number | null;
  purchase_rate_high?: number | null;
  only_ages?: ("13-17" | "18-24" | "25-34" | "35-49" | "50-64" | "65+")[];
  only_interests?: ("local news" | "sports" | "technology" | "health" | "politics" | "entertainment" | "finance" | "lifestyle")[];
}

export interface AdFree {
  people: number;
  buyers: number;
  low: number | null;
  high: number | null;
  can_tell: boolean;
}

export interface AdRules {
  label_ads?: boolean;
  kept_ad_free?: number;
  daily_limit?: number;
}

export interface Against {
  measure: "kept" | "sales";
  same: boolean;
  a: Launches;
  b: Launches;
  a_better: number;
  b_better: number;
  a_loss: number | null;
  b_loss: number | null;
  seed_spread: number;
}

export interface AgeModeration {
  age: number;
  harmful: number;
  missed: number | null;
}

export interface Ask {
  kind: "ship" | "subscription" | "service";
  name: string;
  looks: string | null;
  words: string | null;
}

export interface Audience {
  places?: ("US" | "EU" | "CN")[];
  people: number;
  ages?: ("13-17" | "18-24" | "25-34" | "35-49" | "50-64" | "65+")[];
  interests?: ("local news" | "sports" | "technology" | "health" | "politics" | "entertainment" | "finance" | "lifestyle")[];
  connection_style?: "social_network" | "communities";
  connections?: number;
  friends_know?: number;
  connection_change?: "never" | "slowly" | "quickly";
  leaving_monthly?: number;
}

export interface BesideHarmful {
  views: number;
  share: number;
}

export interface CampaignReport {
  product: string;
  verdict: Verdict;
  views: number;
  spend_minor: number;
  budget_minor: number;
  price_per_thousand_minor: number | null;
  why_no_views: "no budget" | "budget below the price of one view" | "highest price below the market" | "too few simulated people for a budget this small" | "no simulated person matches" | "everyone who matches is kept ad-free" | "ads to these people are not allowed" | "outbid by other ads" | null;
  in_audience: number;
  match: number;
  could_see: number;
  saw: number;
  kept_ad_free: number;
  never_came_across: number;
  median_seen: number;
  most_seen: number;
  top_fifth_share: number | null;
  often: Often[];
  beside_harmful: BesideHarmful | null;
  ad_free: AdFree;
  exposure: Exposure;
}

export interface Card {
  whose: "yours" | "rival";
  place: number;
  by: string;
  headline: string;
  text: string;
  button: string;
  price_minor: number | null;
  labeled: boolean;
  kind: "ship" | "subscription" | "service" | "app";
  picture: string;
  ask: Ask | null;
  asked: string;
}

export interface Check {
  problems: Problem[];
  minutes: number;
  gigabytes: number;
  size_minutes: number[];
  can_repeat: boolean;
  assumed: Input[];
  cards: Card[];
  updated_at: number;
}

export interface Choice {
  value: string;
  name: string;
}

export interface Clear {
  confirm: string;
}

export interface Cleared {
  still_there: string[];
}

export interface ControlInfo {
  path: string;
  label: string;
  step: number;
  advanced: boolean;
  unit: string;
  when: string;
  help: string;
  kind: "text" | "number" | "money" | "percent" | "switch" | "one" | "many" | "each";
  choices: Choice[];
  low: number | null;
  high: number | null;
  multiple_of: number | null;
  max_length: number | null;
  required: boolean;
  looks: boolean;
  default: boolean | number | string | string[] | Record<string, number> | null;
}

export interface Controls {
  controls: ControlInfo[];
  currencies: Currency[];
  run_sizes: RunSizeInfo[];
  starters: Starter[];
  sample_people: SamplePerson[];
}

export interface Currency {
  code: string;
  decimals: number;
}

export interface Evidence {
  events: number;
  fingerprint: string;
  repeat: Repeat;
  moderation: Moderation;
  by_age: AgeModeration[];
  sample: SampleEvent[];
}

export interface Exposure {
  group: ("out" | "free" | "none" | "saw")[];
  seen: number[];
  clicked: number[];
  bought: number[];
  could_by_age: number[];
  views: number[];
  first: number[];
  spend_minor: number[];
  saw_by_age: number[][];
  views_by_age: number[][];
  most_by_day: number | null;
  repeats_after: number | null;
}

export interface Feed {
  posts: Record<string, Post>;
  cards: Card[];
  everyone: Shown[];
  visits: Shown[][];
  harmful: string[];
}

export interface Headline {
  currency: string;
  verdict: string;
  tone: string;
  views: number;
  saw: number;
  spend_minor: number;
  sales: number;
  sales_value_minor: number;
  return_on_spend: number | null;
  kept_minor: number | null;
  simulated_people: number;
  random_seed: number;
  low_minor: number | null;
  high_minor: number | null;
  losing: number | null;
}

export interface Input {
  path: string;
  label: string;
  value: boolean | number | string | string[];
  unit: string;
  source: "entered" | "study" | "assumption";
  note: string;
}

export interface Job {
  id: string;
  name: string;
  plan_id: string | null;
  status: "running" | "done" | "stopped" | "error";
  phase: "running" | "repeating" | "saving";
  progress: number;
  day: number;
  days: number;
  elapsed_s: number;
  expected_s: number;
  run_id: string | null;
  error: string | null;
}

export interface Launch {
  click_rate: number;
  purchase_rate: number;
  sales: number;
  value: number | null;
}

export interface Launches {
  measure: "kept" | "sales" | "cost_per_sale";
  shown: Launch[];
  low: number | null;
  high: number | null;
  failing: number | null;
  text: string;
}

export interface Moderation {
  harmful: number;
  flagged: number;
  removed_at_once: number;
  removed_in_all: number;
  removed_by_mistake: number;
}

export interface Move {
  lever: "click" | "buy" | "price" | "cost";
  lower: number;
  higher: number;
}

export interface NewPlan {
  file: Record<string, unknown>;
}

export interface Often {
  low: number;
  high: number | null;
  people: number;
  views_share: number;
}

export interface Outcome {
  click_rate: number;
  purchase_rate: number;
  clicks: number;
  sales: number;
  sales_value_minor: number;
  return_on_spend: number | null;
  kept_minor: number | null;
  cost_per_sale_minor: number | null;
}

export interface OwnPhoto {
  image: string;
}

export interface PartInfo {
  what: string;
  made_of: string;
  bytes: number;
  there: boolean;
}

export interface PartsState {
  parts: PartInfo[];
  download_bytes: number;
  disk_bytes: number;
  done_bytes: number;
  status: "none" | "installing" | "ready";
  card: string | null;
  why_not: string | null;
  error: string | null;
}

export interface People {
  age: number[];
  interest: number[];
}

export interface PictureData {
  image: string;
}

export interface PicturesSaved {
  count: number;
  bytes: number;
}

export interface Plan {
  id: string;
  file: Record<string, unknown>;
  check: Check;
}

export interface PlanRow {
  id: string;
  name: string;
  updated_at: number;
}

export interface Plans {
  plans: PlanRow[];
}

export interface Platform {
  harmful_level?: "low" | "typical" | "high";
  harmful_shares?: Record<string, number>;
  ai_share?: number;
  flag_precision?: number;
  flag_recall?: number;
  reviewer_accuracy?: number;
  review_delay_hours?: number;
  appeals_reversed?: number;
  feed_order?: "personalized" | "newest" | "random";
  eu_opt_out?: number;
  posts_per_visit?: number;
}

export interface Post {
  by: number;
  hour: number;
  topic: number;
  media: "text" | "image" | "video";
  ai_made: boolean;
  harm: string | null;
  removed: number | null;
  likes: number;
  shares: number;
  saw: number;
  of: number | null;
  words: string | null;
  photo: string | null;
  alt: string | null;
}

export interface Preferences {
  new_currency: "USD" | "EUR" | "GBP" | "AUD" | "BRL" | "CAD" | "CHF" | "CNY" | "CZK" | "DKK" | "HKD" | "HUF" | "IDR" | "ILS" | "INR" | "MXN" | "MYR" | "NOK" | "NZD" | "PHP" | "PLN" | "RON" | "SEK" | "SGD" | "THB" | "TRY" | "ZAR" | "JPY" | "KRW" | "ISK" | "KWD" | "BHD" | "JOD" | "OMR" | "TND";
  also_show: "USD" | "EUR" | "GBP" | "AUD" | "BRL" | "CAD" | "CHF" | "CNY" | "CZK" | "DKK" | "HKD" | "HUF" | "IDR" | "ILS" | "INR" | "MXN" | "MYR" | "NOK" | "NZD" | "PHP" | "PLN" | "RON" | "SEK" | "SGD" | "THB" | "TRY" | "ZAR" | "JPY" | "KRW" | "ISK" | "KWD" | "BHD" | "JOD" | "OMR" | "TND" | null;
  rates: Record<string, Rate>;
  theme: "system" | "light" | "dark";
  motion: "system" | "reduced";
}

export interface Problem {
  path: string;
  message: string;
}

export interface Product {
  name: string;
  category?: "online_shop" | "retail" | "other";
  price_minor: number;
  unit_cost_minor?: number | null;
  weekly_sales?: number;
  kind?: "ship" | "subscription" | "service" | "app";
  looks?: string | null;
  words?: string | null;
  picture?: string | null;
}

export interface ProductReport {
  name: string;
  normal_sales: number;
}

export interface Rate {
  value: string;
  as_of: string | null;
  source: "typed" | "ECB";
}

export interface RateWanted {
  base: "USD" | "EUR" | "GBP" | "AUD" | "BRL" | "CAD" | "CHF" | "CNY" | "CZK" | "DKK" | "HKD" | "HUF" | "IDR" | "ILS" | "INR" | "MXN" | "MYR" | "NOK" | "NZD" | "PHP" | "PLN" | "RON" | "SEK" | "SGD" | "THB" | "TRY" | "ZAR" | "JPY" | "KRW" | "ISK" | "KWD" | "BHD" | "JOD" | "OMR" | "TND";
  quote: "USD" | "EUR" | "GBP" | "AUD" | "BRL" | "CAD" | "CHF" | "CNY" | "CZK" | "DKK" | "HKD" | "HUF" | "IDR" | "ILS" | "INR" | "MXN" | "MYR" | "NOK" | "NZD" | "PHP" | "PLN" | "RON" | "SEK" | "SGD" | "THB" | "TRY" | "ZAR" | "JPY" | "KRW" | "ISK" | "KWD" | "BHD" | "JOD" | "OMR" | "TND";
}

export interface Rename {
  name: string;
}

export interface Repeat {
  checked: boolean;
  same: boolean | null;
  why_not: string | null;
}

export interface Report {
  version: 1;
  scenario: Scenario;
  weeks: number;
  weeks_simulated: number;
  simulated_people: number;
  people_each: number;
  plan: Verdict;
  saw: number;
  campaigns: CampaignReport[];
  products: ProductReport[];
  inputs: Input[];
  people: People;
  visits: Visit[];
  shares: Shares;
  evidence: Evidence;
  feed: Feed | null;
}

export interface Rival {
  name: string;
  budget_minor: number;
  max_cpm_minor?: number | null;
  sells?: string | null;
  picture?: string | null;
}

export interface RunDetail {
  id: string;
  name: string;
  created_at: number;
  elapsed_s: number | null;
  headline: Headline | null;
  report: Report | null;
  plan: Record<string, unknown> | null;
  same_plan: RunRow[];
  text: string | null;
}

export interface RunRefused {
  error: string;
  problems: Problem[];
  job: Job | null;
}

export interface RunRow {
  id: string;
  name: string;
  created_at: number;
  elapsed_s: number | null;
  headline: Headline | null;
}

export interface RunSize {
  simulated_people?: number;
  random_seed?: number;
  repeat_check?: boolean;
}

export interface RunSizeInfo {
  people: number;
  name: string;
  help: string;
}

export interface Runs {
  saved: RunRow[];
  running: Job | null;
}

export interface SampleEvent {
  hour: number;
  kind: string;
  person: number | null;
  item: string | null;
  detail: string;
}

export interface SamplePerson {
  age: number;
  interest: number;
}

export interface SavePlan {
  file: Record<string, unknown>;
  seen: number;
}

export interface Scenario {
  schema_version?: 1;
  name: string;
  currency: "USD" | "EUR" | "GBP" | "AUD" | "BRL" | "CAD" | "CHF" | "CNY" | "CZK" | "DKK" | "HKD" | "HUF" | "IDR" | "ILS" | "INR" | "MXN" | "MYR" | "NOK" | "NZD" | "PHP" | "PLN" | "RON" | "SEK" | "SGD" | "THB" | "TRY" | "ZAR" | "JPY" | "KRW" | "ISK" | "KWD" | "BHD" | "JOD" | "OMR" | "TND";
  business?: string | null;
  goal?: "sales" | "sign_ups" | "known";
  worth_it_if?: "pays" | "target";
  target_cost_minor?: number | null;
  products: Product[];
  audience: Audience;
  platform?: Platform;
  ads?: AdRules;
  campaigns: AdCampaign[];
  rivals?: Rival[];
  run?: RunSize;
}

export interface Scene {
  photo: string;
  where: string;
}

export interface Settings {
  preferences: Preferences;
  folder: string;
}

export interface Shares {
  ads: number;
  harmful: number;
  ai_made: number;
}

export interface Show {
  show: string | null;
}

export interface Shown {
  post: string | null;
  card: number | null;
}

export interface Starter {
  id: string;
  name: string;
  help: string;
  file: Record<string, unknown>;
}

export interface Tries {
  tries: Try[];
  show: string | null;
  chosen: boolean;
  drawing: number | null;
  waiting: boolean;
  error: string | null;
}

export interface Try {
  id: string;
  made: "drawn" | "own" | "ours" | "scene";
  letters: string;
  fine: boolean;
  earlier: boolean;
}

export interface Verdict {
  text: string;
  tone: "good" | "mixed" | "bad" | "unknown";
  low: Outcome;
  expected: Outcome;
  high: Outcome;
  needed_return: number | null;
  break_even_purchase_rate: number | null;
}

export interface Visit {
  person: number;
  age: number;
  interest: number;
  why: "middle" | "bought" | "clicked" | "most";
  hour: number;
  shown: number;
  ads_seen_in_run: number;
  items: VisitItem[];
}

export interface VisitItem {
  kind: "post" | "ad" | "rival";
  id: string;
  by: number;
  topic: number | null;
  media: string | null;
  harm: string | null;
  ai_made: boolean | null;
  likes: number | null;
  views: number | null;
  hours_ago: number | null;
}

export interface WhatIf {
  verdict: Verdict;
  launches: Launches | null;
  moves: Move[];
}

export const DECIMALS: Record<string, number> = { USD: 2, EUR: 2, GBP: 2, AUD: 2, BRL: 2, CAD: 2, CHF: 2, CNY: 2, CZK: 2, DKK: 2, HKD: 2, HUF: 2, IDR: 2, ILS: 2, INR: 2, MXN: 2, MYR: 2, NOK: 2, NZD: 2, PHP: 2, PLN: 2, RON: 2, SEK: 2, SGD: 2, THB: 2, TRY: 2, ZAR: 2, JPY: 0, KRW: 0, ISK: 0, KWD: 3, BHD: 3, JOD: 3, OMR: 3, TND: 3 };
