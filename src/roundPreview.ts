import type { GameState, Observation, TurnKind } from './game/types';
import { CHARACTER_INFO } from './game/data';

export const TURN_BRIEFING: Record<
  TurnKind,
  { name: string; visibility: string; description: string }
> = {
  normal: {
    name: 'Open track',
    visibility: 'Face up',
    description: 'One turn each, clockwise from the first player.',
  },
  tunnel: {
    name: 'Into the tunnel',
    visibility: 'Face down',
    description: 'One turn each. Keep the action secret until it resolves.',
  },
  double: {
    name: 'Speeding up',
    visibility: 'Two face up',
    description: 'Take two consecutive turns before the next player. Play or draw on each.',
  },
  reverse: {
    name: 'Switching',
    visibility: 'Face up · reverse',
    description: 'One turn each, counter-clockwise from the first player.',
  },
};

/** Read only the current public schedule. Counts are opportunities, not predictions. */
export function roundPreviewModel(o: Observation) {
  return {
    turnsEach: o.schedule.filter((s) => s.controller === o.viewer).length,
    totalCards: o.schedule.length,
    firstPlayer: o.bandits
      .filter((b) => b.controller === o.firstPlayer)
      .map((b) => CHARACTER_INFO[b.character].name)
      .join(' & '),
    turns: o.roundCard.turns.map((kind, index) => ({
      kind,
      ...TURN_BRIEFING[kind],
      players: [
        ...new Set(o.schedule.filter((s) => s.turn === index).map((s) => s.controller)),
      ].map((controller) => ({
        controller,
        bandits: o.bandits.filter((b) => b.controller === controller),
        cards: o.schedule.filter((s) => s.turn === index && s.controller === controller).length,
      })),
    })),
  };
}

/** Older in-progress saves should resume; untouched rounds still get their introduction. */
export function restoredReviewedRound(game: GameState | null, saved?: number) {
  if (!game) return -1;
  if (Number.isInteger(saved) && saved! >= -1 && saved! <= game.round) return saved!;
  const untouched =
    (game.phase === 'scheme' || game.phase === 'choose') &&
    game.queue.length === 0 &&
    game.scheduleIndex === 0 &&
    game.selectionIndex === 0 &&
    game.players.every((p) => !p.firstTurnUsed);
  return untouched ? game.round - 1 : game.round;
}
