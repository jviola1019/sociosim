// One dot per simulated person.
import { memo } from "react";
import { useStudio } from "./ui.tsx";

export interface Dot { age: number; interest: number; matches: boolean }

const SIZE = 400;
/** From the middle outward, like seeds in a sunflower. */
const spot = (i: number): [number, number] => {
  const far = 11.2 * Math.sqrt(i + 0.5), turn = i * 2.39996323;
  return [SIZE / 2 + far * Math.cos(turn), SIZE / 2 + far * Math.sin(turn)];
};

/** Filled dots are people the plan is for. They stand in the middle. */
export const Crowd = memo(function Crowd({ people, label }: { people: Dot[]; label: string }) {
  const { controls } = useStudio().controls;
  const names = (path: string) => controls.find((c) => c.path === path)?.choices.map((c) => c.name) ?? [];
  const ages = names("audience.ages"), interests = names("audience.interests");
  const order = people.map((_, i) => i).sort((a, b) => Number(people[b]?.matches) - Number(people[a]?.matches) || a - b);
  const place = new Map(order.map((who, i) => [who, spot(i)]));
  return (
    <svg className="crowd" viewBox={`0 0 ${SIZE} ${SIZE}`} role="img" aria-label={label}>
      {people.map((p, i) => {
        const [x, y] = place.get(i) ?? [0, 0];
        return (
          <circle key={i} className={p.matches ? "in" : ""} r={p.matches ? 7.2 : 5.4} style={{ transform: `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)` }}>
            <title>{`${ages[p.age]}, follows ${interests[p.interest]?.toLowerCase()} most. ${p.matches ? "In" : "Outside"} your audience.`}</title>
          </circle>
        );
      })}
    </svg>
  );
});
