import type { Bandit, Card } from './game/types';

/** A received bullet still belongs to the shooter; Marshal bullets have no bandit color. */
export function cardCharacter(card: Card, bandits: readonly Pick<Bandit, 'id' | 'character'>[]) {
  const owner = card.kind === 'bullet' ? card.source : card.bandit;
  return bandits.find((b) => b.id === owner)?.character;
}
