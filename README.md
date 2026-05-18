# linkedin_seguidores

### Como adicionar libs no lambda

1. Uando o WSL abre

- Cria uma pasta `mkdir pythonlibs`
- Entra nela `cd pythonlibs`
- Executa o código com as libs q deseja e reforçando que deverá ser na pasta criada 
```bash
pip3 install pyarrow requests beautifulsoup4 -t pythonlibs/
```
- Zipa a pasta para usar la no layer  do lambda
```bash
zip -r pythonlibs.zip pythonlibs
```

2. Já existe um Layer para pandas então selecionei ele mesmo para pegar só as outras libs
![img](img/2.LayerPandas.png)

3. Após o processo citado para criar o zip com as libs é só adicionar aqui
(vai criar uma permissão no iam)
![img](img/3.LayerZip.png)

4. Obs: Foi necessária adicionar uma permissão de conexão com o S3 e coloque fullacess
- ![img](img/4.PermissaoIMAS3.png)

5. Foi adicionado um trigger para servir de gatilho para execução do script
- ![img](img/5.Trigger_RodarScript.png)

6. Aumentei o tempo de execução do script para não dar timeout
- ![img](img/6.TempodeExecucao.png)

