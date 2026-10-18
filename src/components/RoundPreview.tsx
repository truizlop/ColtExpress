import { useEffect, useRef, useState, type CSSProperties } from 'react';
import type { EventKind, Observation } from '../game/types';
import { CHARACTER_INFO, EVENT_INFO } from '../game/data';
import { roundPreviewModel } from '../roundPreview';
import { Modal } from './Modal';
import { Portrait } from './Portrait';

function useReducedMotion() {
  const [reduced, setReduced] = useState(
    () => window.matchMedia('(prefers-reduced-motion: reduce)').matches,
  );
  useEffect(() => {
    const media = window.matchMedia('(prefers-reduced-motion: reduce)');
    const change = () => setReduced(media.matches);
    media.addEventListener('change', change);
    return () => media.removeEventListener('change', change);
  }, []);
  return reduced;
}

function EventScene({ event }: { event: EventKind }) {
  const roof = ['braking', 'swivel', 'revenge', 'angryMarshal'].includes(event);
  return (
    <svg className={`round-event-scene event-${event}`} viewBox="0 0 320 130" aria-hidden="true">
      <path d="M6 110H314M6 116H314" stroke="#302c28" strokeWidth="3" />
      {[0, 1, 2].map((i) => (
        <g key={i} transform={`translate(${12 + i * 100} 0)`}>
          <path
            d="M4 62H87V99H4Z"
            fill={i === 0 ? '#36485b' : '#dca55c'}
            stroke="#302c28"
            strokeWidth="3"
          />
          <path d="M0 60H91" stroke="#302c28" strokeWidth="6" />
          <path d="M12 72H78V89H12Z" fill="#fff1d5" />
          <circle cx="20" cy="103" r="8" fill="#302c28" />
          <circle cx="72" cy="103" r="8" fill="#302c28" />
          {i === 0 ? (
            <path
              d="M8 61V45H22V61M40 61V36H79V61"
              fill="#36485b"
              stroke="#302c28"
              strokeWidth="3"
            />
          ) : null}
        </g>
      ))}
      <g className="event-bandit" style={{ '--bandit-y': roof ? '-29px' : '0px' } as CSSProperties}>
        <path
          d="M151 61h15l3 7h-21Zm0 10h15l6 11-6 2-2-7v20h-5V86h-2v11h-5V77l-2 7-6-2Z"
          fill="#74b682"
          stroke="#302c28"
          strokeWidth="1.5"
        />
      </g>
      {['angryMarshal', 'revenge', 'strongbox'].includes(event) ? (
        <path
          className="event-marshal"
          d="m151 85 7-18 7 18 18 1-14 11 5 17-16-10-15 10 4-17-13-11Z"
          transform="translate(0 -18) scale(1 .9)"
          fill="#f4d26e"
          stroke="#302c28"
          strokeWidth="2"
        />
      ) : null}
      {event === 'strongbox' ? (
        <g className="event-prize">
          <rect
            x="169"
            y="70"
            width="23"
            height="20"
            rx="2"
            fill="#f4d26e"
            stroke="#302c28"
            strokeWidth="2"
          />
          <path d="M176 70v-5h9v5M169 78h23" stroke="#302c28" strokeWidth="2" />
        </g>
      ) : null}
      {event === 'hostage' ? (
        <text
          className="event-prize"
          x="54"
          y="27"
          textAnchor="middle"
          fill="#27604b"
          fontSize="22"
          fontWeight="700"
        >
          +$250
        </text>
      ) : null}
      {['pickpocket', 'revenge'].includes(event) ? (
        <g className="event-prize">
          <path
            d="m181 30 11 0-3 7q14 19-5 20-18-3-3-20Z"
            fill="#f4d26e"
            stroke="#302c28"
            strokeWidth="2"
          />
          <text x="183" y="51" fontSize="14" fill="#302c28">
            $
          </text>
        </g>
      ) : null}
      {['rebellion', 'angryMarshal'].includes(event) ? (
        <g className="event-bullets" fill="#f4d26e" stroke="#302c28" strokeWidth="1.5">
          <path d="M150 7q4-6 8 0v15h-8Z" />
          <path d="M174 12q4-6 8 0v15h-8Z" />
        </g>
      ) : null}
      <text x="57" y="129" textAnchor="middle" fontSize="9" fill="#6d5942">
        LOCOMOTIVE
      </text>
      <text x="257" y="129" textAnchor="middle" fontSize="9" fill="#6d5942">
        CABOOSE
      </text>
    </svg>
  );
}

export function RoundPreview({
  o,
  introduction,
  onClose,
}: {
  o: Observation;
  introduction: boolean;
  onClose: () => void;
}) {
  const reduced = useReducedMotion();
  const route = useRef<HTMLOListElement>(null);
  const [completed, setCompleted] = useState(false);
  const [active, setActive] = useState(0),
    [playing, setPlaying] = useState(!reduced),
    [replay, setReplay] = useState(0);
  const model = roundPreviewModel(o),
    count = model.turns.length,
    turn = model.turns[active];
  const event = EVENT_INFO[o.roundCard.event];
  useEffect(() => {
    if (reduced || !playing) return;
    const timer = window.setTimeout(
      () => {
        if (active < count) setActive(active + 1);
        else {
          setPlaying(false);
          setCompleted(true);
        }
      },
      active === count ? 3000 : 2200,
    );
    return () => window.clearTimeout(timer);
  }, [active, count, playing, reduced, replay]);
  useEffect(() => {
    const list = route.current,
      item = list?.children[active] as HTMLElement | undefined;
    if (list && item)
      list.scrollLeft =
        item.offsetLeft - list.offsetLeft - (list.clientWidth - item.clientWidth) / 2;
  }, [active]);
  const select = (index: number) => {
    setActive(index);
    setPlaying(false);
    setCompleted(false);
  };
  return (
    <Modal
      title={`Round ${o.round + 1} of 5`}
      className={`round-preview players-${o.players.length}`}
      dismissible={!introduction}
      onClose={onClose}
    >
      <header className="round-preview-heading">
        <span className="briefing-eyebrow">{o.round === 4 ? 'Last stop' : 'Before the heist'}</span>
        <h3>{o.roundCard.name}</h3>
        <p>
          <strong>{model.firstPlayer}</strong> {o.team ? 'start' : 'starts'} this round.
        </p>
      </header>
      <div className="round-preview-counts">
        <span>
          <b>{model.turnsEach}</b> turns per player
        </span>
        <span>
          Up to <b>{model.totalCards}</b> scheduled cards
        </span>
      </div>
      <p className="round-draw-note">On every turn, play a card or draw 3 instead.</p>
      <ol ref={route} className="round-preview-route" aria-label="Round sequence">
        {model.turns.map((t, i) => (
          <li key={i}>
            <button
              className={active === i ? 'current' : ''}
              aria-current={active === i ? 'step' : undefined}
              onClick={() => select(i)}
            >
              <span className="route-number">{i + 1}</span>
              <span className={`route-cards ${t.kind}`} aria-hidden="true">
                <i />
                <i />
              </span>
              <strong>{t.visibility}</strong>
              <small>{t.kind === 'double' ? '2 turns each' : '1 turn each'}</small>
            </button>
          </li>
        ))}
        <li>
          <button
            className={'route-event ' + (active === count ? 'current' : '')}
            aria-current={active === count ? 'step' : undefined}
            onClick={() => select(count)}
          >
            <span className="route-number">★</span>
            <strong>Round end</strong>
            <small>After actions</small>
          </button>
        </li>
      </ol>
      <div
        className={'round-preview-stage ' + ((playing || completed) && !reduced ? 'animating' : '')}
        key={`${active}-${replay}`}
      >
        {turn ? (
          <>
            <div className="round-stage-copy" aria-live="polite">
              <h4>
                Turn {active + 1} · {turn.name}
              </h4>
              <p>{turn.description}</p>
            </div>
            <div className={'round-deal ' + turn.kind} aria-label="Player order">
              {turn.players.map((player, i) => (
                <div
                  className="round-deal-player"
                  key={player.controller}
                  style={{ '--deal-delay': `${i * 170}ms` } as CSSProperties}
                >
                  <div className="round-deal-cards" aria-hidden="true">
                    {Array.from({ length: player.cards }, (_, n) => (
                      <div
                        key={n}
                        className={`briefing-card ${turn.kind === 'tunnel' ? 'face-down' : ''}`}
                        data-character={
                          player.bandits.length === 1 ? player.bandits[0].character : undefined
                        }
                      >
                        <span>★</span>
                        <small>ACTION</small>
                      </div>
                    ))}
                  </div>
                  <div className="round-deal-portraits">
                    {player.bandits.map((b) => (
                      <Portrait key={b.id} character={b.character} />
                    ))}
                  </div>
                  <span className="round-deal-name">
                    {player.bandits.map((b) => CHARACTER_INFO[b.character].name).join(' & ')}
                  </span>
                </div>
              ))}
            </div>
          </>
        ) : (
          <div className="round-stage-event" aria-live="polite">
            <div>
              <span className="briefing-eyebrow">After every action resolves</span>
              <h4>{event.name}</h4>
              <p>{event.description}</p>
            </div>
            <EventScene event={o.roundCard.event} />
          </div>
        )}
      </div>
      <div
        className="round-event-reminder"
        aria-hidden={!turn}
        style={{ visibility: turn ? 'visible' : 'hidden' }}
      >
        <span>At round’s end</span>
        <strong>{event.name}</strong>
        <p>{event.description}</p>
      </div>
      <div className="round-preview-notes">
        {o.team ? (
          <p>
            These turns belong to each player’s team. A face-up Shoot on an open-track turn can add
            a cover card for the other bandit.
          </p>
        ) : null}
        {o.bandits.some((b) => b.character === 'ghost') ? (
          <p>Ghost may hide the first card played on their first turn.</p>
        ) : null}
      </div>
      <footer className="round-preview-actions">
        <button
          onClick={() => {
            setCompleted(false);
            if (active === count) {
              setActive(0);
              setReplay(replay + 1);
            }
            setPlaying(!playing || active === count);
          }}
          disabled={reduced}
        >
          {reduced
            ? 'Motion reduced'
            : playing
              ? 'Pause preview'
              : active === count
                ? 'Replay preview'
                : 'Play preview'}
        </button>
        <button className="primary" onClick={onClose}>
          {introduction ? `Start round ${o.round + 1}` : 'Back to game'}{' '}
          <span aria-hidden="true">→</span>
        </button>
      </footer>
    </Modal>
  );
}
