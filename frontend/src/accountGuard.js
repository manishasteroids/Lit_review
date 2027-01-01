// Keeps one account's work from showing up for the next person in the same
// browser. App state lives in memory for the life of the tab and paper chats
// are cached in localStorage, neither of which is tied to an account.

const OWNER_KEY = "sift-cache-owner";
const CHAT_PREFIX = "sift-chat:";

function clearChatCache(storage) {
  Object.keys(storage)
    .filter((k) => k.startsWith(CHAT_PREFIX))
    .forEach((k) => storage.removeItem(k));
}

// Returns a handler to call with the signed-in user's id (or null) on every
// auth event. Leaving an account reloads the page, which drops everything
// held in memory. Token refreshes and first sign-in don't reload.
export function createAccountGuard({ storage, reload }) {
  let current = null;
  return function onUser(userId) {
    const previous = current;
    current = userId || null;
    const left = previous !== null && current !== previous;
    try {
      // The owner check also covers an account change between page loads.
      const newOwner = current !== null && storage.getItem(OWNER_KEY) !== current;
      if (left || newOwner) clearChatCache(storage);
      if (newOwner) storage.setItem(OWNER_KEY, current);
    } catch { /* storage blocked: nothing cached to clear */ }
    if (left) reload();
  };
}
