from flask import Flask, render_template

from catalog import validate_catalog
from routes import routes

app = Flask(__name__)
app.register_blueprint(routes)


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True)
