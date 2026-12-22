from flask import Flask, jsonify, request

from . import desk
from .config import DAMAGE_FINE
from .db import session_scope, get_member, get_book

app = Flask(__name__)


@app.post("/loans")
def create_loan():
    body = request.get_json()
    with session_scope() as s:
        ok = desk.borrow(s, get_member(s, body["member"]), get_book(s, body["book"]))
    return jsonify({"lent": ok}), (201 if ok else 409)


@app.post("/returns")
def create_return():
    body = request.get_json()
    with session_scope() as s:
        ok = desk.give_back(
            s, get_member(s, body["member"]), get_book(s, body["book"]), bool(body.get("damaged")), body.get("fine", DAMAGE_FINE)
        )
    return jsonify({"returned": ok}), (200 if ok else 400)


@app.post("/waivers")
def create_waiver():
    body = request.get_json()
    with session_scope() as s:
        desk.waive(s, get_member(s, body["member"]), get_book(s, body["book"]))
    return jsonify({"waived": True}), 201
