# Reprodução dos testes e benchmarks

Usar Linux com CPython 3.12, Rust/Cargo 1.85 ou compatível, compilador e linker C, cabeçalhos Python quando necessários e acesso aos registos de dependências no primeiro build. Executar na raiz do repositório. A instalação destina-se a um ambiente virtual de ensaio, sem ligação ao PostgreSQL.

```sh
cd experiments/rust-medicoes
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-experiment.txt
cargo test --locked --offline
cargo build --release --locked --offline
maturin build --release --locked --manifest-path pyo3/Cargo.toml \
  --interpreter "$(command -v python)" --out target/wheels
python -m pip install target/wheels/sscix_medicoes_native-*.whl
python -m pytest -q
python comparative_benchmark.py > resultados.jsonl
```

O benchmark gera os ficheiros sintéticos num directório temporário e elimina-os quando termina. O resultado JSON Lines inclui medições por motor, dimensão e concorrência, além da caracterização do custo de integração. Para reduzir ruído, evitar outros trabalhos intensivos durante o ensaio. Registar kernel, CPU, afinidade, versões e limites do contentor se houver. Comparar as distribuições entre execuções utilizando o mesmo wheel e a mesma imagem. Os resultados anteriores podem ser reproduzidos com `python benchmark.py ./target/release/sscix-medicoes`.

```sh
printf '100\n-200\n50\n' | ./target/release/sscix-medicoes
python -c 'from comparison import summarize; print(summarize(b"100\n-200\n50", "pyo3"))'
python -m pytest -q test_comparison.py -k fastapi
```

O CLI devolve `3,-50,52500,-200,100`. A função Python devolve a tupla correspondente. O teste FastAPI executa a aplicação de ensaio directamente por ASGI, sem expor um servidor. A extensão está disponível só após instalação do wheel no ambiente experimental. Se não estiver presente, a função Rust dá erro explícito e a referência Python pode ser escolhida deliberadamente.
