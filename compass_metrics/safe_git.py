"""Safe git clone helpers shared by security/document/code-readability metrics.

Avoids shell injection by validating URL/version and invoking git with shell=False.
"""

from __future__ import annotations

import logging
import os
import re
import subprocess
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

ALLOWED_CLONE_HOSTS = frozenset({'github.com', 'gitee.com', 'gitcode.com', 'atomgit.com'})
_REPO_SEGMENT_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
_VERSION_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._/-]*$')
# urlparse 会把 `;id` 拆进 params 并“洗白”path；原串含 shell 元字符必须直接拒绝。
_SHELL_META_RE = re.compile(r'[;|`$&\n\r\t]|\$\(|\$\{')


def check_github_gitee(url):
    if 'github.com' in url:
        return 'github'
    if 'gitee.com' in url:
        return 'gitee'
    if 'gitcode.com' in url:
        return 'gitcode'
    if 'atomgit.com' in url:
        return 'atomgit'
    return None


def safe_clone_target(repo_url, version):
    """Validate repo_url/version for non-shell git clone.

    Returns (host, path, repo_name, version) or None.
    """
    if not repo_url or not version:
        return None
    raw = str(repo_url).strip()
    version = str(version)
    if _SHELL_META_RE.search(raw) or _SHELL_META_RE.search(version):
        return None
    if '://' not in raw:
        raw = 'https://' + raw
    try:
        uri = urlparse(raw)
    except ValueError:
        return None
    if uri.scheme not in ('http', 'https') or uri.username or uri.password:
        return None
    # params 非空通常来自 path 中的 `;...`，即使 path 被洗白也要拒绝。
    if uri.query or uri.fragment or uri.params:
        return None
    host = (uri.hostname or '').lower()
    if host.startswith('www.'):
        host = host[4:]
    if host not in ALLOWED_CLONE_HOSTS:
        return None
    segments = [s for s in uri.path.split('/') if s]
    if segments and segments[-1].lower().endswith('.git'):
        segments[-1] = segments[-1][:-4]
    if len(segments) < 2:
        return None
    if not all(_REPO_SEGMENT_RE.match(s) and '..' not in s for s in segments):
        return None
    if not _VERSION_RE.match(version) or '..' in version:
        return None
    return host, '/'.join(segments), segments[-1], version


# Backward-compatible private alias used by earlier patches/tests.
_safe_clone_target = safe_clone_target


def clone_repo(repo_url, version, tmp_path, get_github_token, get_gitee_token):
    """Clone with validated inputs via subprocess(shell=False).

    get_github_token / get_gitee_token are callables provided by the caller so
    each metrics module can keep its own config/env token resolution.
    """
    safe = safe_clone_target(repo_url, version)
    if safe is None:
        logger.warning('rejected clone request repo_url=%r version=%r', repo_url, version)
        return False, None

    host, path, repo_name, version = safe
    platform = check_github_gitee(f'{host}/{path}')

    if platform == 'github':
        token = get_github_token()
    elif platform == 'gitee':
        token = get_gitee_token()
    elif platform in ('gitcode', 'atomgit'):
        token = os.getenv('GITCODE_TOKEN') or os.getenv('ATOMGIT_TOKEN') or ''
    else:
        logger.warning('rejected clone request unsupported host=%r', host)
        return False, None

    if not os.path.exists(tmp_path):
        os.makedirs(tmp_path)

    clone_path = os.path.join(tmp_path, repo_name)
    new_clone_path = os.path.join(tmp_path, repo_name + "-" + version.replace('/', '_'))
    auth_url = f'https://{token}@{host}/{path}' if token else f'https://{host}/{path}'

    try:
        result = subprocess.run(
            ['git', 'clone', '--branch', version, auth_url, clone_path],
            shell=False,
            timeout=600,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        logger.warning('clone failed repo=%s/%s error=%s', host, path, exc)
        return False, None

    if result.returncode == 0:
        if os.path.exists(clone_path):
            os.rename(clone_path, new_clone_path)
        return True, new_clone_path
    return False, None
