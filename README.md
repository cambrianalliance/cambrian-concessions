# cambrian-concessions

Monthly price concessions A–Z list (England, Wales & N. Ireland), shown in an iframe in the e-CASS Web news article.

- `current.html` – the live list. Rebuilt after each CPE / DHSC concession update.
- `index.html` – same page, so the site root also shows the list.
- `staticwebapp.config.json` – Azure Static Web Apps headers: 5-minute cache, and framing allowed only from e-CASS Web and cambrianalliance.co.uk.

Data source: Community Pharmacy England price concession updates, cross-checked against NHSBSA Drug Tariff notices.
