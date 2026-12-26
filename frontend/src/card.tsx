// A post, and an ad, as people saw them. The words and pictures came after the run.
import type { ReactNode } from "react";
import type { Card, Post } from "./api.gen.ts";
import { clock, count } from "./format.ts";
import { amount } from "./model.ts";
import { Picture, PictureButton, useTries } from "./picture.tsx";
import { Icon } from "./ui.tsx";

const Face = ({ of }: { of?: string }) => <span className="face" aria-hidden="true">{of ? [...of][0]?.toUpperCase() : <Icon name="person" />}</span>;

const By = ({ face, name, children }: { face?: string; name: string; children: ReactNode }) => (
  <div className="by"><Face of={face} /><div><b>{name}</b><small>{children}</small></div></div>
);

/** One ad. `children` is what only its owner is told. */
export function AdCard({ card, currency, children }: { card: Card; currency: string; children?: ReactNode }) {
  const yours = card.whose === "yours", price = card.price_minor === null ? null : amount(card.price_minor, currency);
  const now = useTries(card.picture, card.asked);
  return (
    <div className={yours ? "post ad" : "post"}>
      <By face={card.by} name={card.by}>{card.labeled ? "Sponsored" : "Not labeled as an ad"}</By>
      <Picture card={card} price={price} now={now} />
      <div className="offer"><b>{card.headline}</b><small>{yours ? price : "A rival's ad"}</small><i>{card.button}</i></div>
      {card.text && <p className="says">{card.text}</p>}
      <div className="own">{children}<PictureButton card={card} now={now} /></div>
    </div>
  );
}

const some = (n: number, one: string) => `${count(n)} ${one}${n === 1 ? "" : "s"}`;

/** One post. `harm` is what a harmful one is called. */
export function PostCard({ post: p, topic, harm, people }: { post: Post; topic: string; harm: string; people: number }) {
  const seen = `Seen by ${count(p.saw)} of ${count(people)}`;
  if (p.harm) {
    return (
      <div className="post covered">
        <b>Covered: {harm.toLowerCase()}</b>
        <span>
          Marked as harmful in the simulation, so SocioSim writes no words for it. {seen}
          {p.removed === null ? ", and never removed" : ` before it was removed on ${clock(p.removed)}`}.
        </span>
      </div>
    );
  }
  const photo = p.photo && (
    <div className="pic">
      <img src={`/static/photos/${p.photo}`} alt={p.alt ?? ""} loading="lazy" />
      {p.media === "video" && <span className="over">Video, shown as a photo</span>}
    </div>
  );
  const counts = (
    <p className="counts">
      <span className="in"><Icon name="heart" />{some(p.likes, "like")}</span>
      {p.shares > 0 && <span><Icon name="share" />{some(p.shares, "share")}</span>}
      <span><Icon name="eye" />{seen}</span>
    </p>
  );
  const says = <p className="says">{p.words}</p>, person = (n: number) => `Person ${n}`;
  if (p.of !== null) {
    return (
      <div className="post">
        <By name={person(p.by)}>Shared this on {clock(p.hour)}</By>
        <div className="orig"><By name={person(p.of)}>{topic}</By>{photo}{says}</div>
        {counts}
      </div>
    );
  }
  return (
    <div className={photo ? "post" : "post words"}>
      <By name={person(p.by)}>{topic}, {clock(p.hour)}{p.ai_made && ", made with AI"}</By>
      {photo ? <>{photo}{counts}{says}</> : <>{says}{counts}</>}
    </div>
  );
}
