# Cloudflare's Turnstile checks that a person orders

**Status:** in the code, and off until the site has its keys.

An order costs about 42 cents, and the limit for each visitor counts addresses. Whoever has many addresses gets around it, and can use up the orders of the day and the AI money. So the order page asks Turnstile for a proof, and the server checks it with Cloudflare before anything is paid for.

**What lost:**

- **Only stricter counting of addresses.** We do that too ([0020](0020-limits-from-an-address-we-forget.md)), but a few rented addresses are cheap.
- **Accounts.** They need personal data, and the game has none.
- **A puzzle of our own.** Scripts solve those, and people who use a screen reader often cannot.

**Consequences:**

- The order page loads a script from another company, and its content security policy allows that one address. No other page does, and the script comes only after the click on the button. The privacy page says so.
- When Cloudflare does not answer, nobody can order. Playing goes on.
- Somebody who blocks Cloudflare's script cannot order, and the page says why.
