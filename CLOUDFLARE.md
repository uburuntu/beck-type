# Give Beck Type its own address

Please set up **https://type.rmbk.me/** for [Beck Type](https://github.com/uburuntu/beck-type). Keep GitHub Pages as the host for the simplest setup. It already serves [the demo](https://rmbk.me/beck-type/) from the root of `gh-pages`. Use my existing domain. Do not register or purchase a domain. Leave the apex site, unrelated DNS records and account-wide settings intact.

## Keep GitHub Pages

1. Record the current Pages settings and relevant Cloudflare DNS records for rollback. Check whether `type` is in use. If it is, report the conflict before replacing anything.
2. Use a current version of Git for this SHA-256 repository. Confirm that GitHub has [verified the domain](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages) for `uburuntu`. If needed, add and retain GitHub’s TXT challenge for the subdomain.
3. In **beck-type → Settings → Pages**, [set the custom domain](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site) to `type.rmbk.me`. Pull the resulting `gh-pages` commit. Preserve its root `CNAME` file and `.nojekyll` on every deploy. Keep asset links relative so the demo works at both `/` and `/beck-type/`.
4. In Cloudflare, create a **DNS only** CNAME from `type` to `uburuntu.github.io`. Wait for GitHub to issue the certificate, then enable **Enforce HTTPS**. Allow up to 24 hours.
5. Test HTTPS, the comparison controls and font downloads. Check the old demo URL and the apex site. Report any redirect changes. If existing links break, restore the previous DNS and Pages settings and verify the old site. Report the final URL, DNS and TLS status, and any remaining manual step. Keep credentials out of output and the repo.

## Optional independent Cloudflare hosting

Use this path only if I choose Cloudflare hosting. Leave GitHub Pages live. Cloudflare Pages [cannot clone SHA-256 repositories](https://developers.cloudflare.com/pages/platform/known-issues/). Build with `uv run --locked python becktype.py site`, then use [Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/) for `dist/site`. Verify the preview, then [attach the subdomain](https://developers.cloudflare.com/pages/configuration/custom-domains/) in the Pages dashboard and confirm DNS and HTTPS.
