// Shared ordering helper so every view agrees on habit/section order instead of
// trusting raw API order. Returns a new array sorted ascending by sort_order.
export function sortByOrder<T extends { sort_order: number }>(items: readonly T[]): T[] {
  return [...items].sort((left, right) => left.sort_order - right.sort_order);
}

// Next collision-free sort_order for a create: one past the current maximum,
// never a length (which collides after deletes leave gaps).
export function nextSortOrder(items: readonly { sort_order: number }[]): number {
  return items.reduce((max, item) => Math.max(max, item.sort_order + 1), 0);
}
