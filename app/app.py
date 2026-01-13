from flask import Flask, render_template, request, redirect, url_for
from models.db import init_db
from models.etudiant_model import EtudiantModel

app = Flask(__name__)

# Initialisation de la base de données
init_db()


@app.route("/")
def home():
    return redirect(url_for("list_etudiants"))


@app.route("/etudiants")
def list_etudiants():
    etudiants = EtudiantModel.list_all()
    return render_template("list_etudiants.html", etudiants=etudiants)


@app.route("/etudiants/add", methods=["GET", "POST"])
def add_etudiant():
    if request.method == "POST":
        nom = request.form.get("nom", "").strip()
        addr = request.form.get("addr", "").strip()
        pin = request.form.get("pin", "").strip()

        if nom and addr and pin:
            EtudiantModel.create(nom, addr, pin)

        return redirect(url_for("list_etudiants"))

    return render_template("add_etudiant.html")




if __name__ == "__main__":
    app.run(debug=True)
