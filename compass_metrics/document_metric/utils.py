'''
Descripttion: 
version: V1.0
Author: zyx
Date: 2025-01-16 17:34:10
LastEditors: zyx
LastEditTime: 2025-03-04 17:44:17
'''
import json
import os
import sys

import configparser
import markdown
import requests
import tqdm

from compass_metrics.safe_git import check_github_gitee
from compass_metrics.safe_git import clone_repo as _safe_clone_repo
from compass_metrics.safe_git import safe_clone_target as _safe_clone_target

DATA_PATH = "/data"
NOW_PATH =  os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP_PATH = os.path.join(DATA_PATH,'repos_tmp')
JSON_REPOPATH = os.path.join(DATA_PATH,'json')
config = configparser.ConfigParser()
config.read(os.path.join(NOW_PATH,r'resources/config.ini'))
# 获取 GITEE_TOKEN 和 GITHUB_TOKEN
# print(os.path.join(NOW_PATH,r'resources/config.ini'))
GITEE_TOKEN = config.get('OPEN_CHECKService', 'GITEE_TOKEN')
GITHUB_TOKEN = config.get('OPEN_CHECKService', 'GITHUB_TOKEN')

if not os.path.exists(TMP_PATH):
    os.makedirs(TMP_PATH)
if not os.path.exists(JSON_REPOPATH):
    os.makedirs(JSON_REPOPATH)

def get_github_readme(repo):
    url = f'https://api.github.com/repos/{repo}/readme'
    headers = {'Authorization': f'token {get_github_token()}'}
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return markdown.markdown(response.json()['content'])
    
    else:
        response.raise_for_status()

def get_gitee_readme(repo):
    url = f'https://gitee.com/api/v5/repos/{repo}/readme'
    headers = {'Authorization': f'token {get_gitee_token()}'}
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.json()['content']
    else:
        response.raise_for_status()

def save_json(data, path):
    with open(path, 'w') as f:
        json.dump(data, f, indent=4)
        return True

def load_json(path):
    with open(path, 'r') as f:
        return json.load(f)
    
def get_github_token():
    return os.getenv('GITHUB_TOKEN', GITHUB_TOKEN)

def get_gitee_token():
    return  os.getenv('GITEE_TOKEN', GITEE_TOKEN)

def clone_repo(repo_url, version):
    """
    Clone a repository from GitHub or Gitee.
    Args:
        repo_url (str): The URL of the repository to clone.
    Returns:
        tuple: A tuple containing a boolean and a string. The boolean indicates
               whether the cloning was successful, and the string is the path
               to the cloned repository if successful, otherwise None.
    """
    return _safe_clone_repo(
        repo_url,
        version,
        TMP_PATH,
        get_github_token,
        get_gitee_token,
    )


if __name__ == '__main__':
    # 123s
    # print(get_github_readme('python/cpython'))
    # print(get_gitee_readme('python/cpython'))
    # save_json(get_github_readme('python/cpython'), 'github_readme.json')
    # save_json(get_gitee_readme('python/cpython'), 'gitee_readme.json')
    # print(load_json('github_readme.json'))
    # print(load_json('gitee_readme.json'))
    # print(get_all_github_files('python/cpython'))
    def get_github_versions(repo_url):
        api_url = repo_url.replace("github.com", "api.github.com/repos") + "/tags"
        headers = {
            'Accept': 'application/vnd.github.v3+json',
            'Authorization': f'token {get_github_token()}'
        }
        response = requests.get(api_url, headers=headers)
        if response.status_code == 200:
            tags = response.json()
            versions = [tag['name'] for tag in tags]
            return versions
        else:
            return None
    # repo_url = ["https://github.com/mathjax/MathJax"]
    # print(clone_repo(repo_url,"2.7.6"))
    repo_url = "https://github.com/git-lfs/git-lfs"
    print(get_github_versions(repo_url))