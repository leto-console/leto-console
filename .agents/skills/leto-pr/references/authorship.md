# Автор коммитов

Инвариант (см. `AGENTS.md`): автор — владелец токена, которым пушите. Не тот,
кто в `git log`.

## Почему это ломается

В истории четырёх репозиториев лежат разные личности:

```
leto-console:   rtimur-ai <rtimurai@gmail.com>        -> rtimur-ai
LetoAPI:        Timur <lollipopnote8@gmail.com>       -> TimurRahimov
прошлые сессии: openhands <openhands@all-hands.dev>   -> НЕ ПРИВЯЗАН
```

`git config` клона может быть уже выставлен на `Timur` из прошлой работы, а
`git log -1 --format='%an <%ae>'` выглядит как готовый ответ. Скопировав его,
агент привязывает PR к чужому аккаунту: PR создан `rtimur-ai`, а в авторах
коммитов `TimurRahimov`. Это замечают на ревью, и приходится переделывать.

## Источник истины

```sh
gh api user --jq '.login + " | " + (.id|tostring)'
```

Для `GH_PROJECTS_TOKEN` в `leto-console/*` — `rtimur-ai`, почта
`rtimurai@gmail.com`. Почта именно эта: она привязана к аккаунту, поэтому
коммит получает `author.login = rtimur-ai`.

```sh
git config user.name "rtimur-ai"
git config user.email "rtimurai@gmail.com"
```

## Проверка после пуша

```sh
gh api repos/<org>/<repo>/pulls/<n>/commits \
  --jq '.[]|"\(.commit.author.name) <\(.commit.author.email)> -> \(.author.login // "НЕ ПРИВЯЗАН")"'
```

Ожидаемо: `rtimur-ai <rtimurai@gmail.com> -> rtimur-ai`. `TimurRahimov` или
`НЕ ПРИВЯЗАН` — ошибка.

## Исправление

```sh
git commit --amend --no-edit --reset-author
```

Для нескольких коммитов — `git rebase -i` с `exec git commit --amend --no-edit
--reset-author`. Затем `git push --force-with-lease` в свою задачную ветку.

## `stale info` при force-with-lease

По HTTPS локальный remote-tracking ref часто устарел, и `--force-with-lease`
падает с `(stale info)` даже когда никто ничего не пушил. Надёжнее взять SHA
прямо из удалённого репозитория:

```sh
old=$(git ls-remote "https://x-access-token:${GH_PROJECTS_TOKEN}@github.com/<org>/<repo>.git" \
        refs/heads/<branch> | cut -f1)
git push --force-with-lease=<branch>:$old \
  "https://x-access-token:${GH_PROJECTS_TOKEN}@github.com/<org>/<repo>.git" <branch>
```

`--force-with-lease=<branch>:<sha>` проверяет, что удалённая ветка всё ещё на
ожидаемом коммите, и не перезаписывает чужую работу.
