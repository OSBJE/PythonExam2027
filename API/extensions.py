from flask_sqlalchemy import SQLAlchemy

# Flask-SQLAlchemy only owns the engine and the per-request session here. The entities are
# plain SQLAlchemy classes on DB.base.Base (tables are created from Base.metadata), so DB/ and
# Logic/ never import Flask.
db = SQLAlchemy()
