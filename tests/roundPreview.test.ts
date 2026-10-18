import { describe, expect, it } from 'vitest';
import { createGame, observe, step } from '../src/game/engine';
import { restoredReviewedRound, roundPreviewModel } from '../src/roundPreview';

describe('Round briefing', () => {
  it('describes the actual public schedule for every player count, including double and reverse turns', () => {
    const kinds = new Set<string>();
    for (const players of [2, 3, 4, 5, 6]) {
      for (let seed = 1; seed <= 30; seed++) {
        const game = createGame({ players, seed });
        const o = observe(game, 0),
          model = roundPreviewModel(o);
        const turnsEach = o.roundCard.turns.reduce((n, kind) => n + (kind === 'double' ? 2 : 1), 0);
        expect(model.turnsEach).toBe(turnsEach);
        expect(model.totalCards).toBe(turnsEach * players);
        for (const turn of model.turns) {
          kinds.add(turn.kind);
          expect(turn.players.map((p) => p.controller)).toEqual(
            Array.from(
              { length: players },
              (_, i) => (o.firstPlayer + (turn.kind === 'reverse' ? -i : i) + players) % players,
            ),
          );
          expect(turn.players.every((p) => p.cards === (turn.kind === 'double' ? 2 : 1))).toBe(
            true,
          );
          expect(turn.players.every((p) => p.bandits.length === (players === 2 ? 2 : 1))).toBe(
            true,
          );
        }
      }
    }
    expect([...kinds].sort()).toEqual(['double', 'normal', 'reverse', 'tunnel']);
  });
  it('restores an unfinished preview and does not replay an acknowledged one', () => {
    const game = createGame({ players: 4, seed: 723 });
    expect(restoredReviewedRound(null)).toBe(-1);
    expect(restoredReviewedRound(game, -1)).toBe(-1);
    expect(restoredReviewedRound(game, 0)).toBe(0);
    game.round = 1;
    expect(restoredReviewedRound(game, 0)).toBe(0);
    expect(restoredReviewedRound(game, 1)).toBe(1);
  });
  it('migrates old saves without interrupting a round already in progress', () => {
    const game = createGame({ players: 4, seed: 723, firstPlayer: 0 });
    expect(restoredReviewedRound(game)).toBe(-1);
    expect(restoredReviewedRound(game, 99)).toBe(-1);
    const drawn = step(game, { kind: 'draw' });
    expect(drawn.queue.length).toBe(0);
    expect(restoredReviewedRound(drawn)).toBe(0);
    const duel = createGame({ players: 2, seed: 723, firstPlayer: 0 });
    expect(restoredReviewedRound(duel)).toBe(-1);
    const chosen = step(duel, observe(duel, 0).legal[0]);
    expect(restoredReviewedRound(chosen)).toBe(0);
  });
});
