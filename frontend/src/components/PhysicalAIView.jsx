import React, { useState } from "react";
import { Cpu, PenTool, FlaskConical, ArrowLeft } from "./icons.jsx";
import {
  APPROACHES, COURSES, KIDS, LEARNING, MODELS, PROJECTS, STEPS, TRACKER_CHECKED,
} from "../physicalAIData.js";

/**
 * Physical AI — public overview page. The agent itself is still to come
 * (architecture doc: Phase 4): it will read a selected hypothesis from a
 * Project's `hypothesis` handoff artifact and compile it into robot control
 * code -- see pipeline-wiring-architecture.md's note on a future
 * `physical_ai` workflow slot. Until then this page collects courses,
 * robot learning frameworks, a model tracker and projects by other teams.
 * All of that content lives in ../physicalAIData.js.
 */

const showDate = ({ date, month }) =>
  new Date(date + "T00:00:00Z").toLocaleDateString("en-GB", {
    ...(month ? {} : { day: "numeric" }), month: "short", year: "numeric", timeZone: "UTC",
  });

const domainsOf = (list) => [...new Set(list.map((p) => p.domain))];
const DOMAINS = domainsOf(PROJECTS);

const CSS = `
.pai{--ink:#1b1c22;--mute:#5b6170;--line:#e1e3ec;--accent:#5b4ee0;--tint:#ecebfd;--bg:#f6f7fb;
  background:var(--bg);color:var(--ink);font-family:"Space Grotesk",system-ui,sans-serif;font-size:16px;line-height:1.55;min-height:100vh;padding:64px 24px 80px;box-sizing:border-box}
.pai *{box-sizing:border-box}
.pai-in{max-width:1040px;margin:0 auto}
.pai h1,.pai h2,.pai h3,.pai p,.pai ol,.pai ul{margin:0;padding:0}
.pai a{color:inherit}
.pai a:focus-visible,.pai button:focus-visible{outline:2px solid var(--accent);outline-offset:3px;border-radius:6px}
.pai-hero{display:flex;flex-direction:column;align-items:center;text-align:center;gap:20px}
.pai-home{display:inline-flex;align-items:center;gap:6px;background:none;border:0;font:inherit;font-weight:600;color:var(--mute);cursor:pointer;padding:8px}
.pai-home:hover{color:var(--ink)}
.pai h1{font-size:32px;line-height:1.2;letter-spacing:-.01em}
.pai-flow{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:10px;list-style:none;color:var(--mute)}
.pai-flow li{display:flex;align-items:center;gap:10px}
.pai-icon{color:var(--accent);display:flex}
.pai-flow li span{display:inline-flex;align-items:center;gap:7px;border:1px solid var(--line);border-radius:99px;padding:6px 16px}
.pai-flow li+li::before{content:"→";color:var(--accent)}
.pai-lead{max-width:660px;color:var(--mute);font-size:17px}
.pai-badge{background:var(--tint);color:var(--accent);font-weight:600;border-radius:99px;padding:7px 18px;font-size:15px}
.pai-sec{margin-top:72px}
.pai h2{font-size:25px;line-height:1.25;letter-spacing:-.01em}
.pai-sub{color:var(--mute);max-width:660px;margin-top:8px!important}
.pai-courses{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px;margin-top:28px}
.pai-course{background:#fff;border:1px solid var(--line);border-radius:14px;padding:26px;display:flex;flex-direction:column}
.pai-course h3{font-size:20px;line-height:1.3}
.pai-role{color:var(--accent);font-weight:600;margin-top:4px!important}
.pai-course>p:not(.pai-role){color:var(--mute);margin-top:12px}
.pai-course ol{list-style-position:inside;margin:18px 0 22px}
.pai-course li{padding:9px 0;border-top:1px solid var(--line)}
.pai-course li::marker{color:var(--mute)}
.pai-course li a{text-decoration:none}
.pai-course li a:hover{color:var(--accent);text-decoration:underline}
.pai-cta{margin-top:auto;align-self:flex-start;background:var(--accent);color:#fff!important;text-decoration:none;font-weight:600;padding:10px 18px;border-radius:9px}
.pai-cta:hover{background:#483cc4}
.pai-steps{list-style:none;counter-reset:s;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:24px;background:var(--tint);border-radius:14px;padding:22px 26px!important;margin-top:28px!important}
.pai-steps li{counter-increment:s}
.pai-steps strong{display:block;font-size:18px}
.pai-steps strong::before{content:counter(s) ". ";color:var(--accent)}
.pai-steps span{color:#4a4f60;font-size:15px}
.pai-defs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 40px;margin:26px 0 0}
.pai-defs dt{font-weight:700}
.pai-defs dd{margin:2px 0 0;color:var(--mute)}
.pai-track{list-style:none;margin-top:24px!important;border-top:1px solid #cfd2df}
.pai-track li{display:grid;grid-template-columns:118px minmax(0,1fr) 190px;gap:24px;padding:18px 0!important;border-bottom:1px solid var(--line)}
.pai-track time,.pai-access{font-size:15px;padding-top:3px}
.pai-track time{color:var(--mute);font-variant-numeric:tabular-nums}
.pai-access{font-weight:600}
.pai-access.open{color:#17714a}
.pai-filter{display:flex;flex-wrap:wrap;gap:8px;margin-top:24px}
.pai-filter button{font:inherit;font-size:15px;background:#fff;color:var(--mute);border:1px solid var(--line);border-radius:99px;padding:8px 15px;cursor:pointer}
.pai-filter button:hover{border-color:var(--accent);color:var(--ink)}
.pai-filter button[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:#fff}
.pai-group{display:grid;grid-template-columns:230px minmax(0,1fr);gap:32px;border-top:1px solid #cfd2df;margin-top:32px;padding-top:22px}
.pai-group h3{font-size:18px;line-height:1.35}
.pai-group ul{list-style:none}
.pai-item+.pai-item{border-top:1px solid var(--line);margin-top:18px;padding-top:18px}
.pai-item a{font-weight:700;font-size:18px;text-decoration:none}
.pai-item a:hover{color:var(--accent);text-decoration:underline}
.pai-item a::after{content:" ↗";color:var(--accent);font-weight:400}
.pai-meta{color:var(--mute);font-size:15px}
.pai-item p{max-width:62ch;margin-top:3px}
.pai-note{color:var(--mute);font-size:15px;margin-top:56px!important;border-top:1px solid var(--line);padding-top:20px!important}
@media(max-width:760px){.pai-steps{grid-template-columns:minmax(0,1fr);gap:14px;padding:20px!important}.pai{padding:36px 18px 56px}.pai-courses{grid-template-columns:minmax(0,1fr)}.pai-group{grid-template-columns:minmax(0,1fr);gap:14px}.pai-defs{grid-template-columns:minmax(0,1fr)}.pai-track li{grid-template-columns:minmax(0,1fr);gap:4px}.pai-sec{margin-top:56px}.pai-course{padding:20px}}
`;

const Ext = ({ href, children, ...rest }) => (
  <a href={href} target="_blank" rel="noopener noreferrer" {...rest}>{children}</a>
);

const Filter = ({ label, options, value, onChange }) => (
  <div className="pai-filter" role="group" aria-label={label}>
    {["All", ...options].map((o) => (
      <button type="button" key={o} aria-pressed={value === o} onClick={() => onChange(o)}>{o}</button>
    ))}
  </div>
);

const Groups = ({ items, domains = domainsOf(items) }) =>
  domains.map((d) => (
    <div className="pai-group" key={d}>
      <h3>{d}</h3>
      <ul>
        {items.filter((p) => p.domain === d).map((p) => (
          <li className="pai-item" key={p.name}>
            <Ext href={p.href}>{p.name}</Ext>
            <div className="pai-meta">{p.by} · {p.type}</div>
            <p>{p.text}</p>
          </li>
        ))}
      </ul>
    </div>
  ));

export default function PhysicalAIView({ onBack }) {
  const [domain, setDomain] = useState("All");
  const [approach, setApproach] = useState("All");
  const shown = domain === "All" ? DOMAINS : [domain];

  return (
    <div className="pai">
      <style>{CSS}</style>
      <div className="pai-in">
        <header className="pai-hero">
          {onBack && (
            <button type="button" className="pai-home" onClick={onBack}><ArrowLeft size={14} /> Home</button>
          )}
          <span className="pai-icon"><Cpu size={40} /></span>
          <h1>Physical AI</h1>
          <ul className="pai-flow">
            <li><span><PenTool size={13} /> Hypothesis Agent output</span></li>
            <li><span><Cpu size={13} /> Physical AI</span></li>
            <li><span><FlaskConical size={13} /> Robot control code</span></li>
          </ul>
          <p className="pai-lead">
            Physical AI will take a ranked hypothesis from the Hypothesis Agent and translate it into
            executable code to operate a robot for physical experimentation.
          </p>
          <span className="pai-badge">Our Physical AI agent is coming later</span>
        </header>

        <section className="pai-sec">
          <h2>Learn with NVIDIA Isaac</h2>
          <p className="pai-sub">Two NVIDIA courses that take a robot from a simulated model to a trained skill.</p>
          <div className="pai-courses">
            {COURSES.map((c) => (
              <article className="pai-course" key={c.title}>
                <h3>{c.title}</h3>
                <p className="pai-role">{c.role}</p>
                <p>{c.text}</p>
                <ol>{c.modules.map(([name, href]) => <li key={href}><Ext href={href}>{name}</Ext></li>)}</ol>
                <Ext className="pai-cta" href={c.href}>Open the course</Ext>
              </article>
            ))}
          </div>
        </section>

        <section className="pai-sec">
          <h2>Robot learning pipelines and frameworks</h2>
          <p className="pai-sub">How robots learn skills, and the tools that teach them, grouped by type of robot.</p>
          <ol className="pai-steps">
            {STEPS.map(([name, text]) => <li key={name}><strong>{name}</strong><span>{text}</span></li>)}
          </ol>
          <Groups items={LEARNING} />
        </section>

        <section className="pai-sec">
          <h2>Robot model tracker</h2>
          <p className="pai-sub">Notable machine learning models and research for robots, newest first. Last checked {TRACKER_CHECKED}.</p>
          <dl className="pai-defs">
            {APPROACHES.map(([name, text]) => <div key={name}><dt>{name}</dt><dd>{text}</dd></div>)}
          </dl>
          <Filter label="Filter by approach" options={APPROACHES.map(([name]) => name)} value={approach} onChange={setApproach} />
          <ol className="pai-track">
            {MODELS.filter((m) => approach === "All" || m.kind === approach).map((m) => (
              <li key={m.name}>
                <time dateTime={m.month ? m.date.slice(0, 7) : m.date}>{showDate(m)}</time>
                <div className="pai-item">
                  <Ext href={m.href}>{m.name}</Ext>
                  <div className="pai-meta">{m.by} · {m.kind}</div>
                  <p>{m.text}</p>
                </div>
                <span className={m.access.startsWith("Open") ? "pai-access open" : "pai-access"}>{m.access}</span>
              </li>
            ))}
          </ol>
        </section>

        <section className="pai-sec">
          <h2>Robotics projects by domain</h2>
          <p className="pai-sub">Projects, tools and research from other teams, most of them open source.</p>
          <Filter label="Filter by domain" options={DOMAINS} value={domain} onChange={setDomain} />
          <Groups items={PROJECTS} domains={shown} />
        </section>

        <section className="pai-sec">
          <h2>Robots for children</h2>
          <p className="pai-sub">Educational kits, playful robots and the research behind robot characters. Check each maker's age and privacy guidance first.</p>
          <Groups items={KIDS} />
        </section>

        <p className="pai-note">
          These projects belong to their respective owners. Orcus Intelligence Lab is not affiliated with or endorsed by them. Last checked December 2026.
        </p>
      </div>
    </div>
  );
}
