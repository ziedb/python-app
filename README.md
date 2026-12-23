# python-app

Code source dans `src/`, tests unitaires dans `test/`, front-end dans `public/`.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

python src/app.py      # http://localhost:3000 (variable PORT pour changer)
pytest                 # tests unitaires
```

En production, un seul processus, car les tâches sont gardées en mémoire :

```bash
gunicorn --chdir src --bind 0.0.0.0:3000 --workers 1 --threads 4 app:app
```
