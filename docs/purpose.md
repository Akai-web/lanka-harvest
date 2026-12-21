# LankaHarvest: Purpose and Planned Screens

## Purpose

LankaHarvest is a local Sri Lankan produce marketplace and price comparison board that connects farmers and buyers directly. It helps small-scale farmers share available harvests and transparent prices per kilogram. Buyers can browse and filter local listings, compare prices, and contact sellers directly to arrange pickup.

## Planned Functionality

The planned local database uses a `listings` table for harvest listings and an `inquiries` table for buyer pickup inquiries linked by `listing_id`. Planned listing actions include creating, viewing, filtering, editing, updating status, and deleting listings. Buyers will be able to submit pickup inquiries through forms with server-side validation.

## Planned Screens

- **Home/Listings:** Browse available harvests and filter local listings.
- **Add/Edit Crop:** Create or update harvest listing information.
- **Details + Buyer Inquiry:** Review listing details and send a direct pickup inquiry.

## Project Constraints and Reminders

- Use a local database only (SQLite, MySQL, or PostgreSQL); SQLite is the planned starting point.
- Do not use external AI APIs at runtime.
- Use custom HTML and CSS without prebuilt UI component libraries.
- Keep original wireframes and sketches in `design/`.
- Start local configuration from `.env.example`, and document exact Python/Flask setup and run commands in the project README once the application is built.
