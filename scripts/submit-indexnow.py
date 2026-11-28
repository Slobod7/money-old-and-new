#!/usr/bin/env python3
"""Tell search engines which pages are new, changed or gone, with IndexNow (indexnow.org).

IndexNow is a ping: a site sends the addresses of pages it has added, changed or removed, and the search engines that
take part come and crawl them. One request to api.indexnow.org reaches all of them: Bing, Yandex, Seznam, Naver, Yep,
the Internet Archive and Amazon's crawler in November 2026 (the list is indexnow.org/searchengines.json). Google
doesn't take part. DuckDuckGo, Yahoo and Ecosia show results from Bing's index, so they hear about it through Bing.

What it does (run by .github/workflows/indexnow.yml every three hours):
  1. Reads the live sitemap, https://moneyoldandnew.com/sitemap.xml, so it never sends a page GitHub Pages hasn't
     published yet. A data page's lastmod there follows its data (_includes/page-modified.html), so a data update
     counts as a change without anyone editing the page.
  2. Compares each address and lastmod with the list it saved after its last successful send.
  3. Sends the pages that are new, changed or gone. A new or removed page also sends the home page and its section
     page (/articles/ or /data/), whose lists change with it but which carry no lastmod of their own.
  4. Saves the new list only when the send worked. With no saved list (the first run, or a lost cache) it sends every
     page once.

The key: the file <key>.txt at the repository root holds the same 32 characters as its name. Search engines fetch it
from https://moneyoldandnew.com/<key>.txt to check the addresses are ours, so the script checks it is live first.

Failures. A send that fails for a reason worth retrying (no connection, IndexNow busy or rate-limiting, the sitemap or
key file not reachable) prints a warning and is tried again on the next run; the run fails only once that has gone on
for a day. Anything that needs a person (IndexNow refusing the key or the addresses, a sitemap that looks wrong, a
missing or mismatched key file) fails the run straight away. Either way the old list stays, so nothing is skipped.

Run it from the repository root:
  python3 scripts/submit-indexnow.py --state .indexnow-state.json            send, and save the list there
  python3 scripts/submit-indexnow.py --state .indexnow-state.json --dry-run  show what it would send; send and save nothing
Standard library only, with the download helper of update-oil-data.py.
"""

import argparse
import datetime as dt
import importlib.util
import json
import os
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

_spec = importlib.util.spec_from_file_location('update_oil_data', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'update-oil-data.py'))
oil = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(oil)

ROOT = oil.ROOT
SITE = 'https://moneyoldandnew.com'
HOST = 'moneyoldandnew.com'
HOME = SITE + '/'
SITEMAP_URL = SITE + '/sitemap.xml'
ENDPOINT = 'https://api.indexnow.org/indexnow'
USER_AGENT = 'moneyoldandnew-data/1.0 (+https://moneyoldandnew.com)'
KEY_FILE = re.compile(r'^([0-9a-f]{32})\.txt$')
SITEMAP_NS = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
MIN_PAGES = 10                         # 21 in November 2026; fewer than 10 means the sitemap is broken
MAX_URLS = 10000                       # IndexNow's limit for one request
GIVE_UP_AFTER = dt.timedelta(hours=24)  # how long retryable failures go on before the run fails


class Retry(Exception):
    """Worth trying again on the next run."""


class Stop(Exception):
    """Needs a person: fail the run."""


# The key ------------------------------------------------------------------------------------------

def read_key(root=ROOT):
    """The key, from the one <key>.txt at the repository root, which must hold its own name."""
    names = sorted(n for n in os.listdir(root) if KEY_FILE.match(n))
    if len(names) != 1:
        raise Stop('There should be exactly one IndexNow key file (32 lowercase hex characters, .txt) at the '
                   'repository root, not {}: {}'.format(len(names), ', '.join(names) or 'none'))
    key = KEY_FILE.match(names[0]).group(1)
    with open(os.path.join(root, names[0]), encoding='utf-8') as f:
        text = f.read().strip()
    if text != key:
        raise Stop('{} should contain exactly its own name, {}'.format(names[0], key))
    return key


def key_location(key):
    return '{}/{}.txt'.format(SITE, key)


def check_live_key(key, get):
    """The search engines fetch the key file before trusting a send, so check it is published and matches."""
    try:
        body = get(key_location(key))
    except oil.DataError as e:
        raise Retry('The key file isn\'t reachable on the live site yet: {}'.format(e))
    if body.decode('utf-8', 'replace').strip() != key:
        raise Stop('{} on the live site doesn\'t match the key in the repository'.format(key_location(key)))


# The sitemap --------------------------------------------------------------------------------------

def parse_sitemap(data):
    """{address: lastmod} from sitemap.xml; lastmod is '' for a page that has none."""
    try:
        tree = ET.fromstring(data)
    except ET.ParseError as e:
        raise Stop('The live sitemap.xml isn\'t valid XML: {}'.format(e))
    pages = {}
    for url in tree.findall(SITEMAP_NS + 'url'):
        loc = (url.findtext(SITEMAP_NS + 'loc') or '').strip()
        if not loc.startswith(HOME):
            raise Stop('The sitemap lists an address on another site: {!r}'.format(loc))
        pages[loc] = (url.findtext(SITEMAP_NS + 'lastmod') or '').strip()
    if len(pages) < MIN_PAGES or HOME not in pages:
        raise Stop('The live sitemap looks incomplete: {} pages{}'.format(
            len(pages), '' if HOME in pages else ', and no home page'))
    return pages


def section(url):
    """The section page an address sits in (…/articles/x/ → …/articles/), or None for a page at the top level."""
    parts = [p for p in url[len(SITE):].split('/') if p]
    return '{}/{}/'.format(SITE, parts[0]) if len(parts) > 1 else None


def to_send(old, new):
    """The addresses to send, sorted. old is None on a first run, which sends every page."""
    if old is None:
        return sorted(new)
    added = new.keys() - old.keys()
    removed = old.keys() - new.keys()
    if len(removed) > len(old) / 2:
        raise Stop('{} of the {} pages sent last time are missing from the sitemap. Stopping rather than telling '
                   'search engines they are gone'.format(len(removed), len(old)))
    urls = added | removed | {u for u in new.keys() & old.keys() if new[u] != old[u]}
    for u in added | removed:
        urls.add(HOME)
        if section(u) in new:
            urls.add(section(u))
    return sorted(urls)


# Sending ------------------------------------------------------------------------------------------

def post_json(url, body):
    """POST body as JSON. Returns (status, start of the response text); raises Retry if the server can't be reached."""
    req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'), method='POST', headers={
        'Content-Type': 'application/json; charset=utf-8', 'User-Agent': USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, resp.read(500).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read(500).decode('utf-8', 'replace')
    except (urllib.error.URLError, OSError) as e:   # no connection, DNS, timeouts
        raise Retry('Couldn\'t reach {}: {}'.format(url, e))


# What each answer means, from indexnow.org/documentation
REFUSED = {
    400: 'the request was malformed',
    403: 'the key wasn\'t valid (key file not found, or it doesn\'t match)',
    422: 'some addresses aren\'t on {} or don\'t match the key\'s location'.format(HOST),
}


def send(key, urls, post):
    if len(urls) > MAX_URLS:
        raise Stop('{} addresses is more than IndexNow takes in one request ({})'.format(len(urls), MAX_URLS))
    status, text = post(ENDPOINT, {'host': HOST, 'key': key, 'keyLocation': key_location(key), 'urlList': urls})
    if status in (200, 202):   # 202: received, the key is still being checked
        return status
    if status == 429 or status >= 500:
        raise Retry('IndexNow answered HTTP {} ({}). Trying again on the next run'.format(
            status, 'too many requests' if status == 429 else 'a server error'))
    raise Stop('IndexNow refused the send with HTTP {}: {}. {}'.format(
        status, REFUSED.get(status, 'an unexpected answer'), text.strip()[:200]))


# The saved list -----------------------------------------------------------------------------------

def iso(t):
    return t.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def load_state(path):
    """{'pages': {address: lastmod} or None, 'sent': time or None, 'failing_since': time or None}."""
    empty = {'pages': None, 'sent': None, 'failing_since': None}
    if not os.path.exists(path):
        return empty
    try:
        with open(path, encoding='utf-8') as f:
            state = json.load(f)
        if state.get('pages') is not None and not isinstance(state['pages'], dict):
            raise ValueError('pages is not a list of addresses')
    except (ValueError, OSError) as e:
        print('::warning::The saved list in {} can\'t be read ({}), so every page will be sent again'.format(path, e))
        return empty
    return {k: state.get(k) for k in empty}


def save_state(path, state):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(state, f, indent=1, sort_keys=True)
        f.write('\n')
    os.replace(tmp, path)


# The run ------------------------------------------------------------------------------------------

def run(state_path, dry_run=False, now=None, get=oil.fetch, post=post_json, root=ROOT):
    """Returns True when it saved the list (so the workflow should keep it). Raises Stop when the run should fail."""
    now = now or dt.datetime.now(dt.timezone.utc)
    key = read_key(root)
    state = load_state(state_path)
    try:
        try:
            pages = parse_sitemap(get(SITEMAP_URL))
        except oil.DataError as e:
            raise Retry('Couldn\'t download the live sitemap: {}'.format(e))
        urls = to_send(state['pages'], pages)
        if not urls:
            print('Nothing is new, changed or gone since the last send.')
            if state['failing_since'] and not dry_run:
                save_state(state_path, dict(state, failing_since=None))
                return True
            return False
        first = state['pages'] is None
        print('{} {} page{}{}:'.format('Would send' if dry_run else 'Sending', len(urls), '' if len(urls) == 1 else 's',
                                       ' (no saved list, so every page)' if first else ''))
        for u in urls:
            print('  ' + u)
        if dry_run:
            try:
                check_live_key(key, get)
                print('The key file is live and matches.')
            except (Retry, Stop) as e:
                print('Not sent. Note: {}'.format(e))
            return False
        check_live_key(key, get)
        status = send(key, urls, post)
    except Retry as e:
        if dry_run:
            print('::warning::{}'.format(e))
            return False
        since = state['failing_since'] or iso(now)
        if now - dt.datetime.strptime(since, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc) > GIVE_UP_AFTER:
            raise Stop('Sending has failed since {}, more than a day. Latest: {}'.format(since, e))
        print('::warning::{} Failing since {}; the run will fail if this goes on for a day.'.format(e, since))
        if since != state['failing_since']:
            save_state(state_path, dict(state, failing_since=since))
            return True
        return False
    print('IndexNow accepted it (HTTP {}).'.format(status))
    save_state(state_path, {'pages': pages, 'sent': iso(now), 'failing_since': None})
    return True


def main(argv=None):
    p = argparse.ArgumentParser(description='Send new, changed and removed pages to IndexNow.')
    p.add_argument('--state', required=True, help='the JSON file holding what was sent last time')
    p.add_argument('--dry-run', action='store_true', help='show what would be sent; send and save nothing')
    args = p.parse_args(argv)
    try:
        saved = run(args.state, dry_run=args.dry_run)
    except Stop as e:   # nothing was saved: the cached list (and any failing_since in it) stays as it was
        print('::error::{}'.format(e))
        _output(False)
        return 1
    _output(saved)
    return 0


def _output(save):
    """Tell the workflow whether to keep the list in its cache."""
    path = os.environ.get('GITHUB_OUTPUT')
    if path:
        with open(path, 'a', encoding='utf-8') as f:
            f.write('save={}\n'.format('true' if save else 'false'))


if __name__ == '__main__':
    sys.exit(main())
