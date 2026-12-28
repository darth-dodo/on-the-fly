# Design

Short on purpose: the change follows what the other endings do.

- **A fourth status, `gaveUp`, next to `won`, `wrongWarrant` and `timeout`.** The ending, the count and the share text already follow the status. Lost: reusing `timeout`, because its text says that no time is left and the totals would mix two things.
- **A fixed text, not one from the case file.** Older and private cases have no text for it, and nod would need one more field that can go wrong and costs tokens.
- **The question opens in the page's own way of asking**, if there is one, or in a `<dialog>`. Lost: `confirm()`, because it cannot look like the game and some embedded browsers block it.
- **The liar's text must know the new status.** Today it stays silent only for `timeout`, so without a change a given up liar case would say who lied.
- **Risk:** a button that is too loud makes people stop. So it is plain, below the notebook, and never next to the flights.
