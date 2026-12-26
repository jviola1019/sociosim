// What people saw, post by post: a fair sample for everyone, and whole visits of single people.
import { useEffect, useId, useRef, useState } from "react";
import type { Feed, Report, Shown, Visit } from "../api.gen.ts";
import { AdCard, PostCard } from "../card.tsx";
import { count, percent } from "../format.ts";
import { nameOf } from "../picture.tsx";
import { Group, Picks } from "../ui.tsx";
import { useNames } from "./feed.tsx";
import { wording } from "./summary.tsx";

const AT_ONCE = 9;              // posts, and as many again with "Show more"
type Only = "all" | "ads" | "harm";

const WHY: Record<Visit["why"], string> = {
  middle: ", about as many as the middle person", bought: ", clicked one and bought", clicked: " and clicked one", most: ", the most of anyone",
};

/** "Your ad was 1 in 41 of everything people saw" */
export function headline({ campaigns }: Report, feed: Feed | null): string {
  const yours = campaigns.reduce((sum, c) => sum + c.exposure.seen.reduce((a, b) => a + b, 0), 0);
  if (!feed || !yours) return "What people saw";
  const one = Math.round(feed.views / yours), ads = campaigns.length > 1 ? "Your ads were" : "Your ad was";
  return one > 1 ? `${ads} 1 in ${count(one)} of everything people saw` : `${ads} most of what people saw`;
}

export function Posts({ report, feed }: { report: Report; feed: Feed }) {
  const { visits, shares, simulated_people: people, scenario } = report, w = wording(report), names = useNames(), group = useId();
  const [whose, setWhose] = useState(0), [only, setOnly] = useState<Only>("all"), [most, setMost] = useState(AT_ONCE);
  const list = useRef<HTMLOListElement>(null), visit = visits[whose - 1], everything = visit ? feed.visits[whose - 1] ?? [] : feed.everyone;
  const harmful = (x: Shown) => Boolean(x.post && feed.posts[x.post]?.harm);
  const all = only === "ads" ? everything.filter((x) => x.card !== null)
    : only === "all" ? everything
      : visit ? everything.filter(harmful) : feed.harmful.map((post) => ({ post, card: null }));
  // The new ones come before the button, so a reader without a mouse is taken to the first of them.
  useEffect(() => { if (most > AT_ONCE) list.current?.querySelector<HTMLElement>(`:scope > :nth-child(${most - AT_ONCE + 1})`)?.focus({ preventScroll: true }); }, [most]);
  const show = (change: () => void) => { change(); setMost(AT_ONCE); };
  const day = (v: Visit) => Math.floor(v.hour / 24) + 1;
  const feeds = [["Everyone", `A fair sample of all ${count(feed.views)} views, with each ad once.`],
    ...visits.map((v) => [`Person ${v.person}, day ${day(v)}`,
      `${names.ages[v.age]?.name}, follows ${names.topics[v.interest]?.value} most. Saw ${count(v.ads_seen_in_run)} ${v.ads_seen_in_run === 1 ? "ad" : "ads"}${w(WHY[v.why])}.`])];
  const nothing = visit ? "There are none in this visit."
    : only === "ads" ? "Nobody saw an ad." : only === "harm" ? "Nobody saw a harmful post." : "Nobody posted anything.";

  const item = (x: Shown, n: number) => {
    if (x.card === null) {
      const post = feed.posts[x.post ?? ""];
      return post && <PostCard post={post} people={people} topic={names.topics[post.topic]?.name ?? ""}
        harm={names.harms.find((h) => h.value === post.harm)?.name ?? post.harm ?? ""} />;
    }
    const card = feed.cards[x.card];
    if (!card) return null;
    if (all.findIndex((other) => other.card === x.card) < n)
      return <p className="again"><b>{nameOf(card)}</b> again, {card.labeled ? "sponsored" : "not labeled as an ad"}</p>;
    const c = card.whose === "yours" ? report.campaigns[card.place] : undefined;
    return (
      <AdCard card={card} currency={scenario.currency}>
        {c && c.saw > 0 && <span>Your ad. {percent(c.saw / c.could_see)} of the people who could see it did, about {count(c.views / c.saw)} {Math.round(c.views / c.saw) === 1 ? "time" : "times"} each.</span>}
      </AdCard>
    );
  };

  return (
    <div className="scroll-feed">
      <div className="rail-side">
        {visits.length > 0 && (
          <Group legend="Whose feed?" className="asks">
            {feeds.map(([name, about], n) => (
              <label key={name}>
                <input type="radio" name={group} checked={n === whose} onChange={() => show(() => setWhose(n))} />
                <span><b>{name}</b><small>{about}</small></span>
              </label>
            ))}
          </Group>
        )}
        <Picks legend="Show only" value={only} onChange={(v) => show(() => setOnly(v))}
          options={[["all", "Everything"], ["ads", "Ads"], ["harm", "Harmful posts"]]} />
        <p className="note">
          Likes, shares and views are counts from the {count(people)} simulated people. In the whole run, {percent(shares.harmful)} of what people saw was harmful and {percent(shares.ai_made)} was made with AI.
        </p>
      </div>
      <div>
        {all.length > 0
          ? <ol className="posts" ref={list} aria-label={visit ? `What person ${visit.person} saw, in order` : "Posts"} key={`${whose} ${only}`}>
              {all.slice(0, most).map((x, n) => <li key={n} tabIndex={-1}>{item(x, n)}</li>)}
            </ol>
          : <p className="none">{nothing}</p>}
        {most < all.length ? <button className="btn" type="button" onClick={() => setMost(most + AT_ONCE)}>Show more</button>
          : visit && only === "all" && visit.shown > all.length && <p className="note">These are the first {all.length} of {visit.shown} in this visit.</p>}
      </div>
    </div>
  );
}
