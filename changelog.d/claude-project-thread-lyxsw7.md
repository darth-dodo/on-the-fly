Added: a check that a person orders a case, by Cloudflare Turnstile. It is off until the site has its keys
Added: a private way to report a weakness, in SECURITY.md
Changed: nod writes up to 100 cases a day for the whole site. It was 30
Changed: in a case that only you have seen, a source is a link only when it leads to Wikipedia
Fixed: the five orders a day now count for a whole home, also with IPv6
Internal: the server stops reading a request that is longer than it may be
Internal: browsers remember to open the site only with https
Internal: the Sprite's own address can be private, with a token for the Worker and the deploys (#223)
Internal: hide.py says how to clear Cloudflare's copy of the list
Internal: the deploy uses the environment "production", so its keys can belong to main alone
Internal: a repaired package in the tool that deploys the Worker, and the audit looks there too
