# Credenciais do VPS

Este documento referencia as credenciais operacionais salvas no `.env` local.
O arquivo `.env` nao deve ser commitado e ja esta listado no `.gitignore`.

## Acesso SSH

- Host: `${VPS_HOST}`
- Usuario: `${VPS_USER}`
- Target SSH: `${VPS_SSH_TARGET}`
- Caminho do projeto no VPS: `${VPS_APP_PATH}`
- Autenticacao: `${VPS_AUTH}`

## Comando de acesso

```powershell
ssh $env:VPS_SSH_TARGET
```

Ou diretamente:

```powershell
ssh oraclepro@20.162.13.7
```

## Atualizacao do projeto no VPS

Depois de fazer push do repositorio local, executar no VPS:

```powershell
git -C C:\oraclepro stash
git -C C:\oraclepro pull
git -C C:\oraclepro stash pop
```

Se houver conflito em `config/settings.json`, preservar a versao do VPS:

```powershell
git -C C:\oraclepro checkout --theirs config/settings.json
git -C C:\oraclepro add config/settings.json
git -C C:\oraclepro stash drop
```
