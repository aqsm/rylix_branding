# rylix_branding

Installed on every Rylix site. On install and after every migrate it sets:

- System Settings: app name "Rylix Suite"
- Website Settings: app name, app logo, favicon, splash image
- Navbar Settings: app logo

It also loads `rylix.css` in the desk for Rylix colours. Replace the placeholder files in `rylix_branding/public/images/` with the real logo when it is ready, then run `bench build --app rylix_branding` and `bench --site all migrate`.

License: MIT.
