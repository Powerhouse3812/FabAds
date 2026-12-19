import json, sys
sys.path.insert(0, '/home/user/FabAds/analytics-dashboard')
from queries import Q

def command(sql):
    one = ' '.join(sql.split())
    body = json.dumps({"query": one, "filters": {"filterTestAccounts": True}, "truncate": False}, separators=(', ', ': '))
    assert '{{' not in body.replace('{{days}}', '') and '}}' not in body.replace('{{days}}', ''), 'stray double brace'
    return 'call --json execute-sql ' + body

if __name__ == '__main__':
    names = sys.argv[1:] or list(Q)
    for n in names:
        print('###', n)
        print(command(Q[n]['sql']).replace('{{days}}', '30'))
