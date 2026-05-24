import os
from flask import Flask, render_template, request, redirect, url_for, flash, g
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret")
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:password@localhost/university")


# ─── DB helpers ──────────────────────────────────────────────────────────────

def get_db():
    if "db" not in g:
        g.db = psycopg2.connect(DATABASE_URL)
    return g.db


@app.teardown_appcontext
def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def qry(sql, args=(), one=False):
    """Execute SELECT, return list of RealDicts (or one dict)."""
    cur = get_db().cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(sql, args)
    rv = cur.fetchall()
    return (rv[0] if rv else None) if one else rv


def exe(sql, args=()):
    """Execute INSERT/UPDATE/DELETE and commit."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute(sql, args)
    conn.commit()


# ─── Main menu ───────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


# ═══════════════════════════════════════════════════════════════════════════════
#  FORMS — CRUD for every table
# ═══════════════════════════════════════════════════════════════════════════════

# ── Особа ────────────────────────────────────────────────────────────────────

@app.route("/osoby")
def osoby():
    rows = qry('SELECT * FROM "Особа" ORDER BY "ПІБ"')
    return render_template("osoby.html", rows=rows)


@app.route("/osoby/new", methods=["GET", "POST"])
def osoby_new():
    if request.method == "POST":
        try:
            exe('INSERT INTO "Особа"("паспорт","ПІБ","дата_народження","email") VALUES(%s,%s,%s,%s)',
                (request.form["паспорт"], request.form["ПІБ"],
                 request.form["дата_народження"] or None,
                 request.form["email"] or None))
            flash("Особу додано", "success")
            return redirect(url_for("osoby"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("osoby_form.html", row=None)


@app.route("/osoby/<pid>/edit", methods=["GET", "POST"])
def osoby_edit(pid):
    row = qry('SELECT * FROM "Особа" WHERE "паспорт"=%s', (pid,), one=True)
    if request.method == "POST":
        try:
            exe('UPDATE "Особа" SET "ПІБ"=%s,"дата_народження"=%s,"email"=%s WHERE "паспорт"=%s',
                (request.form["ПІБ"], request.form["дата_народження"] or None,
                 request.form["email"] or None, pid))
            flash("Особу оновлено", "success")
            return redirect(url_for("osoby"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("osoby_form.html", row=row)


@app.route("/osoby/<pid>/delete", methods=["POST"])
def osoby_delete(pid):
    try:
        exe('DELETE FROM "Особа" WHERE "паспорт"=%s', (pid,))
        flash("Особу видалено", "success")
    except Exception as e:
        get_db().rollback()
        flash(str(e), "danger")
    return redirect(url_for("osoby"))


# ── Факультет ─────────────────────────────────────────────────────────────────

@app.route("/fakultety")
def fakultety():
    rows = qry('SELECT * FROM "Факультет" ORDER BY "назва_факультету"')
    return render_template("fakultety.html", rows=rows)


@app.route("/fakultety/new", methods=["GET", "POST"])
def fakultety_new():
    if request.method == "POST":
        try:
            exe('INSERT INTO "Факультет"("назва_факультету","декан") VALUES(%s,%s)',
                (request.form["назва_факультету"], request.form["декан"] or None))
            flash("Факультет додано", "success")
            return redirect(url_for("fakultety"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("fakultety_form.html", row=None)


@app.route("/fakultety/<path:name>/edit", methods=["GET", "POST"])
def fakultety_edit(name):
    row = qry('SELECT * FROM "Факультет" WHERE "назва_факультету"=%s', (name,), one=True)
    if request.method == "POST":
        try:
            exe('UPDATE "Факультет" SET "декан"=%s WHERE "назва_факультету"=%s',
                (request.form["декан"] or None, name))
            flash("Факультет оновлено", "success")
            return redirect(url_for("fakultety"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("fakultety_form.html", row=row)


@app.route("/fakultety/<path:name>/delete", methods=["POST"])
def fakultety_delete(name):
    try:
        exe('DELETE FROM "Факультет" WHERE "назва_факультету"=%s', (name,))
        flash("Факультет видалено", "success")
    except Exception as e:
        get_db().rollback()
        flash(str(e), "danger")
    return redirect(url_for("fakultety"))


# ── Кафедра ───────────────────────────────────────────────────────────────────

@app.route("/kafedry")
def kafedry():
    rows = qry('SELECT * FROM "Кафедра" ORDER BY "назва_факультету","назва_кафедри"')
    return render_template("kafedry.html", rows=rows)


@app.route("/kafedry/new", methods=["GET", "POST"])
def kafedry_new():
    fakultety_list = qry('SELECT "назва_факультету" FROM "Факультет" ORDER BY 1')
    if request.method == "POST":
        try:
            exe('INSERT INTO "Кафедра"("назва_кафедри","аудиторія","назва_факультету") VALUES(%s,%s,%s)',
                (request.form["назва_кафедри"], request.form["аудиторія"] or None,
                 request.form["назва_факультету"]))
            flash("Кафедру додано", "success")
            return redirect(url_for("kafedry"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("kafedry_form.html", row=None, fakultety_list=fakultety_list)


@app.route("/kafedry/<path:key>/edit", methods=["GET", "POST"])
def kafedry_edit(key):
    name_k, name_f = key.split("|", 1)
    row = qry('SELECT * FROM "Кафедра" WHERE "назва_кафедри"=%s AND "назва_факультету"=%s',
              (name_k, name_f), one=True)
    fakultety_list = qry('SELECT "назва_факультету" FROM "Факультет" ORDER BY 1')
    if request.method == "POST":
        try:
            exe('UPDATE "Кафедра" SET "аудиторія"=%s,"назва_факультету"=%s WHERE "назва_кафедри"=%s AND "назва_факультету"=%s',
                (request.form["аудиторія"] or None, request.form["назва_факультету"],
                 name_k, name_f))
            flash("Кафедру оновлено", "success")
            return redirect(url_for("kafedry"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("kafedry_form.html", row=row, fakultety_list=fakultety_list)


@app.route("/kafedry/<path:key>/delete", methods=["POST"])
def kafedry_delete(key):
    name_k, name_f = key.split("|", 1)
    try:
        exe('DELETE FROM "Кафедра" WHERE "назва_кафедри"=%s AND "назва_факультету"=%s',
            (name_k, name_f))
        flash("Кафедру видалено", "success")
    except Exception as e:
        get_db().rollback()
        flash(str(e), "danger")
    return redirect(url_for("kafedry"))


# ── Група ─────────────────────────────────────────────────────────────────────

@app.route("/grupy")
def grupy():
    rows = qry('SELECT * FROM "Група" ORDER BY "шифр_групи"')
    return render_template("grupy.html", rows=rows)


@app.route("/grupy/new", methods=["GET", "POST"])
def grupy_new():
    if request.method == "POST":
        try:
            exe('INSERT INTO "Група"("шифр_групи","назва","курс") VALUES(%s,%s,%s)',
                (request.form["шифр_групи"], request.form["назва"] or None,
                 request.form["курс"] or None))
            flash("Групу додано", "success")
            return redirect(url_for("grupy"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("grupy_form.html", row=None)


@app.route("/grupy/<gid>/edit", methods=["GET", "POST"])
def grupy_edit(gid):
    row = qry('SELECT * FROM "Група" WHERE "шифр_групи"=%s', (gid,), one=True)
    if request.method == "POST":
        try:
            exe('UPDATE "Група" SET "назва"=%s,"курс"=%s WHERE "шифр_групи"=%s',
                (request.form["назва"] or None, request.form["курс"] or None, gid))
            flash("Групу оновлено", "success")
            return redirect(url_for("grupy"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("grupy_form.html", row=row)


@app.route("/grupy/<gid>/delete", methods=["POST"])
def grupy_delete(gid):
    try:
        exe('DELETE FROM "Група" WHERE "шифр_групи"=%s', (gid,))
        flash("Групу видалено", "success")
    except Exception as e:
        get_db().rollback()
        flash(str(e), "danger")
    return redirect(url_for("grupy"))


# ── Дисципліна ────────────────────────────────────────────────────────────────

@app.route("/dystsypliny")
def dystsypliny():
    rows = qry('SELECT * FROM "Дисципліна" ORDER BY "назва"')
    return render_template("dystsypliny.html", rows=rows)


@app.route("/dystsypliny/new", methods=["GET", "POST"])
def dystsypliny_new():
    if request.method == "POST":
        try:
            exe('INSERT INTO "Дисципліна"("код_предмету","назва","кредити") VALUES(%s,%s,%s)',
                (request.form["код_предмету"], request.form["назва"],
                 request.form["кредити"] or None))
            flash("Дисципліну додано", "success")
            return redirect(url_for("dystsypliny"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("dystsypliny_form.html", row=None)


@app.route("/dystsypliny/<did>/edit", methods=["GET", "POST"])
def dystsypliny_edit(did):
    row = qry('SELECT * FROM "Дисципліна" WHERE "код_предмету"=%s', (did,), one=True)
    if request.method == "POST":
        try:
            exe('UPDATE "Дисципліна" SET "назва"=%s,"кредити"=%s WHERE "код_предмету"=%s',
                (request.form["назва"], request.form["кредити"] or None, did))
            flash("Дисципліну оновлено", "success")
            return redirect(url_for("dystsypliny"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("dystsypliny_form.html", row=row)


@app.route("/dystsypliny/<did>/delete", methods=["POST"])
def dystsypliny_delete(did):
    try:
        exe('DELETE FROM "Дисципліна" WHERE "код_предмету"=%s', (did,))
        flash("Дисципліну видалено", "success")
    except Exception as e:
        get_db().rollback()
        flash(str(e), "danger")
    return redirect(url_for("dystsypliny"))


# ── Викладач ─────────────────────────────────────────────────────────────────

@app.route("/vykladachi")
def vykladachi():
    rows = qry('''
        SELECT v."паспорт", o."ПІБ", v."ступінь", v."посада",
               v."назва_кафедри", v."назва_факультету",
               n."ПІБ" AS "ПІБ_наставника"
        FROM "Викладач" v
        JOIN "Особа" o ON o."паспорт"=v."паспорт"
        LEFT JOIN "Особа" n ON n."паспорт"=v."наставник_паспорт"
        ORDER BY o."ПІБ"
    ''')
    return render_template("vykladachi.html", rows=rows)


@app.route("/vykladachi/new", methods=["GET", "POST"])
def vykladachi_new():
    osoby_list = qry('''SELECT o."паспорт", o."ПІБ" FROM "Особа" o
        WHERE o."паспорт" NOT IN (SELECT "паспорт" FROM "Викладач")
        AND o."паспорт" NOT IN (SELECT "паспорт" FROM "Студент")
        ORDER BY o."ПІБ"''')
    kafedry_list = qry('SELECT "назва_кафедри","назва_факультету" FROM "Кафедра" ORDER BY 1')
    vykladachi_list = qry('SELECT v."паспорт", o."ПІБ" FROM "Викладач" v JOIN "Особа" o ON o."паспорт"=v."паспорт" ORDER BY o."ПІБ"')
    if request.method == "POST":
        try:
            exe('INSERT INTO "Викладач"("паспорт","ступінь","посада","назва_кафедри","назва_факультету","наставник_паспорт") VALUES(%s,%s,%s,%s,%s,%s)',
                (request.form["паспорт"],
                 request.form["ступінь"] or None,
                 request.form["посада"] or None,
                 request.form["назва_кафедри"] or None,
                 request.form["назва_факультету"] or None,
                 request.form["наставник_паспорт"] or None))
            flash("Викладача додано", "success")
            return redirect(url_for("vykladachi"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("vykladachi_form.html", row=None,
                           osoby_list=osoby_list, kafedry_list=kafedry_list,
                           vykladachi_list=vykladachi_list)


@app.route("/vykladachi/<pid>/edit", methods=["GET", "POST"])
def vykladachi_edit(pid):
    row = qry('SELECT * FROM "Викладач" WHERE "паспорт"=%s', (pid,), one=True)
    kafedry_list = qry('SELECT "назва_кафедри","назва_факультету" FROM "Кафедра" ORDER BY 1')
    vykladachi_list = qry('SELECT v."паспорт", o."ПІБ" FROM "Викладач" v JOIN "Особа" o ON o."паспорт"=v."паспорт" WHERE v."паспорт"!=%s ORDER BY o."ПІБ"', (pid,))
    if request.method == "POST":
        try:
            exe('UPDATE "Викладач" SET "ступінь"=%s,"посада"=%s,"назва_кафедри"=%s,"назва_факультету"=%s,"наставник_паспорт"=%s WHERE "паспорт"=%s',
                (request.form["ступінь"] or None,
                 request.form["посада"] or None,
                 request.form["назва_кафедри"] or None,
                 request.form["назва_факультету"] or None,
                 request.form["наставник_паспорт"] or None,
                 pid))
            flash("Викладача оновлено", "success")
            return redirect(url_for("vykladachi"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    osoby_row = qry('SELECT "ПІБ" FROM "Особа" WHERE "паспорт"=%s', (pid,), one=True)
    return render_template("vykladachi_form.html", row=row,
                           osoby_row=osoby_row,
                           kafedry_list=kafedry_list,
                           vykladachi_list=vykladachi_list)


@app.route("/vykladachi/<pid>/delete", methods=["POST"])
def vykladachi_delete(pid):
    try:
        exe('DELETE FROM "Викладач" WHERE "паспорт"=%s', (pid,))
        flash("Викладача видалено", "success")
    except Exception as e:
        get_db().rollback()
        flash(str(e), "danger")
    return redirect(url_for("vykladachi"))


# ── Студент ───────────────────────────────────────────────────────────────────

@app.route("/studenty")
def studenty():
    rows = qry('''
        SELECT s."паспорт", o."ПІБ", s."рік_вступу", s."шифр_групи"
        FROM "Студент" s JOIN "Особа" o ON o."паспорт"=s."паспорт"
        ORDER BY o."ПІБ"
    ''')
    return render_template("studenty.html", rows=rows)


@app.route("/studenty/new", methods=["GET", "POST"])
def studenty_new():
    osoby_list = qry('''SELECT o."паспорт", o."ПІБ" FROM "Особа" o
        WHERE o."паспорт" NOT IN (SELECT "паспорт" FROM "Студент")
        AND o."паспорт" NOT IN (SELECT "паспорт" FROM "Викладач")
        ORDER BY o."ПІБ"''')
    grupy_list = qry('SELECT "шифр_групи","назва" FROM "Група" ORDER BY 1')
    if request.method == "POST":
        try:
            exe('INSERT INTO "Студент"("паспорт","рік_вступу","шифр_групи") VALUES(%s,%s,%s)',
                (request.form["паспорт"],
                 request.form["рік_вступу"] or None,
                 request.form["шифр_групи"] or None))
            flash("Студента додано", "success")
            return redirect(url_for("studenty"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("studenty_form.html", row=None,
                           osoby_list=osoby_list, grupy_list=grupy_list)


@app.route("/studenty/<pid>/edit", methods=["GET", "POST"])
def studenty_edit(pid):
    row = qry('SELECT * FROM "Студент" WHERE "паспорт"=%s', (pid,), one=True)
    grupy_list = qry('SELECT "шифр_групи","назва" FROM "Група" ORDER BY 1')
    if request.method == "POST":
        try:
            exe('UPDATE "Студент" SET "рік_вступу"=%s,"шифр_групи"=%s WHERE "паспорт"=%s',
                (request.form["рік_вступу"] or None,
                 request.form["шифр_групи"] or None, pid))
            flash("Студента оновлено", "success")
            return redirect(url_for("studenty"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    osoby_row = qry('SELECT "ПІБ" FROM "Особа" WHERE "паспорт"=%s', (pid,), one=True)
    return render_template("studenty_form.html", row=row, osoby_row=osoby_row,
                           grupy_list=grupy_list)


@app.route("/studenty/<pid>/delete", methods=["POST"])
def studenty_delete(pid):
    try:
        exe('DELETE FROM "Студент" WHERE "паспорт"=%s', (pid,))
        flash("Студента видалено", "success")
    except Exception as e:
        get_db().rollback()
        flash(str(e), "danger")
    return redirect(url_for("studenty"))


# ── Залікова книжка ───────────────────────────────────────────────────────────

@app.route("/zalikovi")
def zalikovi():
    rows = qry('''
        SELECT z."серія_номер", z."дата_видачі", z."паспорт_студента", o."ПІБ"
        FROM "Залікова_книжка" z
        JOIN "Студент" s ON s."паспорт"=z."паспорт_студента"
        JOIN "Особа" o ON o."паспорт"=s."паспорт"
        ORDER BY o."ПІБ"
    ''')
    return render_template("zalikovi.html", rows=rows)


@app.route("/zalikovi/new", methods=["GET", "POST"])
def zalikovi_new():
    studenty_list = qry('''SELECT s."паспорт", o."ПІБ" FROM "Студент" s
        JOIN "Особа" o ON o."паспорт"=s."паспорт"
        WHERE s."паспорт" NOT IN (SELECT "паспорт_студента" FROM "Залікова_книжка" WHERE "паспорт_студента" IS NOT NULL)
        ORDER BY o."ПІБ"''')
    if request.method == "POST":
        try:
            exe('INSERT INTO "Залікова_книжка"("серія_номер","дата_видачі","паспорт_студента") VALUES(%s,%s,%s)',
                (request.form["серія_номер"],
                 request.form["дата_видачі"] or None,
                 request.form["паспорт_студента"] or None))
            flash("Залікову книжку додано", "success")
            return redirect(url_for("zalikovi"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("zalikovi_form.html", row=None, studenty_list=studenty_list)


@app.route("/zalikovi/<sid>/edit", methods=["GET", "POST"])
def zalikovi_edit(sid):
    row = qry('SELECT * FROM "Залікова_книжка" WHERE "серія_номер"=%s', (sid,), one=True)
    studenty_list = qry('''SELECT s."паспорт", o."ПІБ" FROM "Студент" s
        JOIN "Особа" o ON o."паспорт"=s."паспорт" ORDER BY o."ПІБ"''')
    if request.method == "POST":
        try:
            exe('UPDATE "Залікова_книжка" SET "дата_видачі"=%s,"паспорт_студента"=%s WHERE "серія_номер"=%s',
                (request.form["дата_видачі"] or None,
                 request.form["паспорт_студента"] or None, sid))
            flash("Залікову книжку оновлено", "success")
            return redirect(url_for("zalikovi"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("zalikovi_form.html", row=row, studenty_list=studenty_list)


@app.route("/zalikovi/<sid>/delete", methods=["POST"])
def zalikovi_delete(sid):
    try:
        exe('DELETE FROM "Залікова_книжка" WHERE "серія_номер"=%s', (sid,))
        flash("Залікову книжку видалено", "success")
    except Exception as e:
        get_db().rollback()
        flash(str(e), "danger")
    return redirect(url_for("zalikovi"))


# ── Викладає ──────────────────────────────────────────────────────────────────

@app.route("/vykladaye")
def vykladaye():
    rows = qry('''
        SELECT vd."паспорт", o."ПІБ", vd."код_предмету", d."назва", vd."шифр_групи"
        FROM "Викладає" vd
        JOIN "Особа" o ON o."паспорт"=vd."паспорт"
        JOIN "Дисципліна" d ON d."код_предмету"=vd."код_предмету"
        ORDER BY o."ПІБ", d."назва"
    ''')
    return render_template("vykladaye.html", rows=rows)


@app.route("/vykladaye/new", methods=["GET", "POST"])
def vykladaye_new():
    vyk_list = qry('SELECT v."паспорт", o."ПІБ" FROM "Викладач" v JOIN "Особа" o ON o."паспорт"=v."паспорт" ORDER BY o."ПІБ"')
    dys_list = qry('SELECT "код_предмету","назва" FROM "Дисципліна" ORDER BY "назва"')
    gr_list = qry('SELECT "шифр_групи","назва" FROM "Група" ORDER BY 1')
    if request.method == "POST":
        try:
            exe('INSERT INTO "Викладає"("паспорт","код_предмету","шифр_групи") VALUES(%s,%s,%s)',
                (request.form["паспорт"], request.form["код_предмету"], request.form["шифр_групи"]))
            flash("Запис додано", "success")
            return redirect(url_for("vykladaye"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("vykladaye_form.html", row=None,
                           vyk_list=vyk_list, dys_list=dys_list, gr_list=gr_list)


@app.route("/vykladaye/<path:key>/delete", methods=["POST"])
def vykladaye_delete(key):
    pid, kod, gid = key.split("|")
    try:
        exe('DELETE FROM "Викладає" WHERE "паспорт"=%s AND "код_предмету"=%s AND "шифр_групи"=%s',
            (pid, kod, gid))
        flash("Запис видалено", "success")
    except Exception as e:
        get_db().rollback()
        flash(str(e), "danger")
    return redirect(url_for("vykladaye"))


# ── Отримання оцінки ──────────────────────────────────────────────────────────

@app.route("/otsinky")
def otsinky():
    rows = qry('''
        SELECT oo."паспорт", o."ПІБ", oo."код_предмету", d."назва",
               oo."оцінка", oo."дата"
        FROM "Отримання_оцінки" oo
        JOIN "Особа" o ON o."паспорт"=oo."паспорт"
        JOIN "Дисципліна" d ON d."код_предмету"=oo."код_предмету"
        ORDER BY o."ПІБ", d."назва", oo."дата"
    ''')
    return render_template("otsinky.html", rows=rows)


@app.route("/otsinky/new", methods=["GET", "POST"])
def otsinky_new():
    st_list = qry('SELECT s."паспорт", o."ПІБ" FROM "Студент" s JOIN "Особа" o ON o."паспорт"=s."паспорт" ORDER BY o."ПІБ"')
    dys_list = qry('SELECT "код_предмету","назва" FROM "Дисципліна" ORDER BY "назва"')
    if request.method == "POST":
        try:
            exe('INSERT INTO "Отримання_оцінки"("паспорт","код_предмету","оцінка","дата") VALUES(%s,%s,%s,%s)',
                (request.form["паспорт"], request.form["код_предмету"],
                 request.form["оцінка"] or None, request.form["дата"] or None))
            flash("Оцінку додано", "success")
            return redirect(url_for("otsinky"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("otsinky_form.html", row=None, st_list=st_list, dys_list=dys_list)


@app.route("/otsinky/<path:key>/edit", methods=["GET", "POST"])
def otsinky_edit(key):
    pid, kod, dat = key.split("|")
    row = qry('SELECT * FROM "Отримання_оцінки" WHERE "паспорт"=%s AND "код_предмету"=%s AND "дата"=%s',
              (pid, kod, dat), one=True)
    st_list = qry('SELECT s."паспорт", o."ПІБ" FROM "Студент" s JOIN "Особа" o ON o."паспорт"=s."паспорт" ORDER BY o."ПІБ"')
    dys_list = qry('SELECT "код_предмету","назва" FROM "Дисципліна" ORDER BY "назва"')
    if request.method == "POST":
        try:
            exe('UPDATE "Отримання_оцінки" SET "оцінка"=%s WHERE "паспорт"=%s AND "код_предмету"=%s AND "дата"=%s',
                (request.form["оцінка"] or None, pid, kod, dat))
            flash("Оцінку оновлено", "success")
            return redirect(url_for("otsinky"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("otsinky_form.html", row=row, st_list=st_list, dys_list=dys_list)


@app.route("/otsinky/<path:key>/delete", methods=["POST"])
def otsinky_delete(key):
    pid, kod, dat = key.split("|")
    try:
        exe('DELETE FROM "Отримання_оцінки" WHERE "паспорт"=%s AND "код_предмету"=%s AND "дата"=%s',
            (pid, kod, dat))
        flash("Оцінку видалено", "success")
    except Exception as e:
        get_db().rollback()
        flash(str(e), "danger")
    return redirect(url_for("otsinky"))


# ── Входить ───────────────────────────────────────────────────────────────────

@app.route("/vkhodyт")
def vkhodyt():
    rows = qry('''
        SELECT v."шифр_групи", v."код_предмету", d."назва" AS "назва_дисципліни"
        FROM "Входить" v
        JOIN "Дисципліна" d ON d."код_предмету"=v."код_предмету"
        ORDER BY v."шифр_групи", d."назва"
    ''')
    return render_template("vkhodyt.html", rows=rows)


@app.route("/vkhodyт/new", methods=["GET", "POST"])
def vkhodyt_new():
    gr_list = qry('SELECT "шифр_групи","назва" FROM "Група" ORDER BY 1')
    dys_list = qry('SELECT "код_предмету","назва" FROM "Дисципліна" ORDER BY "назва"')
    if request.method == "POST":
        try:
            exe('INSERT INTO "Входить"("шифр_групи","код_предмету") VALUES(%s,%s)',
                (request.form["шифр_групи"], request.form["код_предмету"]))
            flash("Запис додано", "success")
            return redirect(url_for("vkhodyt"))
        except Exception as e:
            get_db().rollback()
            flash(str(e), "danger")
    return render_template("vkhodyt_form.html", row=None, gr_list=gr_list, dys_list=dys_list)


@app.route("/vkhodyт/<path:key>/delete", methods=["POST"])
def vkhodyt_delete(key):
    gid, kod = key.split("|")
    try:
        exe('DELETE FROM "Входить" WHERE "шифр_групи"=%s AND "код_предмету"=%s', (gid, kod))
        flash("Запис видалено", "success")
    except Exception as e:
        get_db().rollback()
        flash(str(e), "danger")
    return redirect(url_for("vkhodyt"))


# ═══════════════════════════════════════════════════════════════════════════════
#  QUERIES
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/queries")
def queries():
    return render_template("queries.html")


@app.route("/queries/q1")
def q1():
    """Студенти з середньою оцінкою вище X"""
    x = request.args.get("x", "")
    rows = None
    if x:
        rows = qry('''
            SELECT o."ПІБ", s."шифр_групи",
                   ROUND(AVG(oo."оцінка"), 2) AS "середня_оцінка",
                   COUNT(oo."оцінка")          AS "кількість_оцінок"
            FROM "Студент" s
            JOIN "Особа" o ON o."паспорт" = s."паспорт"
            JOIN "Отримання_оцінки" oo ON oo."паспорт" = s."паспорт"
            GROUP BY o."ПІБ", s."шифр_групи"
            HAVING AVG(oo."оцінка") > %s
            ORDER BY "середня_оцінка" DESC
        ''', (x,))
    return render_template("q1.html", rows=rows, x=x)


@app.route("/queries/q2")
def q2():
    """Викладачі, що викладають дисципліну X групі з курсу Y"""
    x = request.args.get("x", "")
    y = request.args.get("y", "")
    rows = None
    dys_list = qry('SELECT "код_предмету","назва" FROM "Дисципліна" ORDER BY "назва"')
    if x and y:
        rows = qry('''
            SELECT DISTINCT o."ПІБ", v."посада", v."назва_кафедри",
                   d."назва" AS "дисципліна", g."шифр_групи", g."курс"
            FROM "Викладає" vd
            JOIN "Викладач" v ON v."паспорт" = vd."паспорт"
            JOIN "Особа" o ON o."паспорт" = v."паспорт"
            JOIN "Дисципліна" d ON d."код_предмету" = vd."код_предмету"
            JOIN "Група" g ON g."шифр_групи" = vd."шифр_групи"
            WHERE vd."код_предмету" = %s AND g."курс" = %s
            ORDER BY o."ПІБ"
        ''', (x, y))
    return render_template("q2.html", rows=rows, x=x, y=y, dys_list=dys_list)


@app.route("/queries/q3")
def q3():
    """Дисципліни (>X кредитів), які вивчають студенти, що вступили після року Y"""
    x = request.args.get("x", "")
    y = request.args.get("y", "")
    rows = None
    if x and y:
        rows = qry('''
            SELECT DISTINCT d."код_предмету", d."назва", d."кредити",
                   COUNT(DISTINCT s."паспорт") AS "кількість_студентів"
            FROM "Студент" s
            JOIN "Входить" v ON v."шифр_групи" = s."шифр_групи"
            JOIN "Дисципліна" d ON d."код_предмету" = v."код_предмету"
            WHERE s."рік_вступу" >= %s AND d."кредити" > %s
            GROUP BY d."код_предмету", d."назва", d."кредити"
            ORDER BY d."кредити" DESC, d."назва"
        ''', (y, x))
    return render_template("q3.html", rows=rows, x=x, y=y)


@app.route("/queries/q4")
def q4():
    """Групи, де середня оцінка з дисципліни X перевищує Y балів"""
    x = request.args.get("x", "")
    y = request.args.get("y", "")
    rows = None
    dys_list = qry('SELECT "код_предмету","назва" FROM "Дисципліна" ORDER BY "назва"')
    if x and y:
        rows = qry('''
            SELECT g."шифр_групи", g."назва", g."курс",
                   ROUND(AVG(oo."оцінка"), 2) AS "середня_оцінка",
                   COUNT(oo."оцінка")          AS "кількість_оцінок"
            FROM "Група" g
            JOIN "Студент" s ON s."шифр_групи" = g."шифр_групи"
            JOIN "Отримання_оцінки" oo ON oo."паспорт" = s."паспорт"
            WHERE oo."код_предмету" = %s
            GROUP BY g."шифр_групи", g."назва", g."курс"
            HAVING AVG(oo."оцінка") > %s
            ORDER BY "середня_оцінка" DESC
        ''', (x, y))
    return render_template("q4.html", rows=rows, x=x, y=y, dys_list=dys_list)


@app.route("/queries/q5")
def q5():
    """Викладачі факультету X з посадою Y"""
    x = request.args.get("x", "")
    y = request.args.get("y", "")
    rows = None
    fak_list = qry('SELECT "назва_факультету" FROM "Факультет" ORDER BY 1')
    if x and y:
        rows = qry('''
            SELECT o."ПІБ", v."ступінь", v."посада",
                   v."назва_кафедри", v."назва_факультету"
            FROM "Викладач" v
            JOIN "Особа" o ON o."паспорт" = v."паспорт"
            WHERE v."назва_факультету" = %s AND v."посада" ILIKE %s
            ORDER BY o."ПІБ"
        ''', (x, f"%{y}%"))
    return render_template("q5.html", rows=rows, x=x, y=y, fak_list=fak_list)


# ── Запити з множинними порівняннями ─────────────────────────────────────────

@app.route("/queries/q6")
def q6():
    """Студенти, що вивчають точно такі ж дисципліни, як студент із паспортом X
       (реляційне ділення — подвійний NOT EXISTS)"""
    x = request.args.get("x", "")
    rows = None
    st_list = qry('SELECT s."паспорт", o."ПІБ" FROM "Студент" s JOIN "Особа" o ON o."паспорт"=s."паспорт" ORDER BY o."ПІБ"')
    if x:
        rows = qry('''
            SELECT o2."ПІБ", s2."паспорт", s2."шифр_групи"
            FROM "Студент" s2
            JOIN "Особа" o2 ON o2."паспорт" = s2."паспорт"
            WHERE s2."паспорт" <> %s
              AND NOT EXISTS (
                  SELECT v."код_предмету"
                  FROM "Входить" v
                  WHERE v."шифр_групи" = (
                      SELECT "шифр_групи" FROM "Студент" WHERE "паспорт" = %s
                  )
                  EXCEPT
                  SELECT v2."код_предмету"
                  FROM "Входить" v2
                  WHERE v2."шифр_групи" = s2."шифр_групи"
              )
              AND NOT EXISTS (
                  SELECT v3."код_предмету"
                  FROM "Входить" v3
                  WHERE v3."шифр_групи" = s2."шифр_групи"
                  EXCEPT
                  SELECT v4."код_предмету"
                  FROM "Входить" v4
                  WHERE v4."шифр_групи" = (
                      SELECT "шифр_групи" FROM "Студент" WHERE "паспорт" = %s
                  )
              )
            ORDER BY o2."ПІБ"
        ''', (x, x, x))
    return render_template("q6.html", rows=rows, x=x, st_list=st_list)


@app.route("/queries/q7")
def q7():
    """Викладачі, що викладають усі дисципліни групи X
       (реляційне ділення — NOT EXISTS / EXCEPT)"""
    x = request.args.get("x", "")
    rows = None
    gr_list = qry('SELECT "шифр_групи","назва" FROM "Група" ORDER BY 1')
    if x:
        rows = qry('''
            SELECT o."ПІБ", v."паспорт", v."посада", v."назва_кафедри"
            FROM "Викладач" v
            JOIN "Особа" o ON o."паспорт" = v."паспорт"
            WHERE NOT EXISTS (
                SELECT вх."код_предмету"
                FROM "Входить" вх
                WHERE вх."шифр_групи" = %s
                EXCEPT
                SELECT vd."код_предмету"
                FROM "Викладає" vd
                WHERE vd."паспорт" = v."паспорт"
            )
            ORDER BY o."ПІБ"
        ''', (x,))
    return render_template("q7.html", rows=rows, x=x, gr_list=gr_list)


# ═══════════════════════════════════════════════════════════════════════════════
#  REPORTS
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/reports")
def reports():
    return render_template("reports.html")


@app.route("/reports/r1")
def r1():
    """Академічна успішність по групах"""
    rows = qry('''
        SELECT g."шифр_групи", g."назва", g."курс",
               COUNT(DISTINCT s."паспорт")     AS "кількість_студентів",
               COUNT(oo."оцінка")              AS "всього_оцінок",
               ROUND(AVG(oo."оцінка"), 2)      AS "середня_оцінка",
               MIN(oo."оцінка")                AS "мінімальна",
               MAX(oo."оцінка")                AS "максимальна",
               SUM(CASE WHEN oo."оцінка" >= 90 THEN 1 ELSE 0 END) AS "відмінники",
               SUM(CASE WHEN oo."оцінка" >= 75 AND oo."оцінка" < 90 THEN 1 ELSE 0 END) AS "добре",
               SUM(CASE WHEN oo."оцінка" >= 60 AND oo."оцінка" < 75 THEN 1 ELSE 0 END) AS "задовільно",
               SUM(CASE WHEN oo."оцінка" < 60 THEN 1 ELSE 0 END)  AS "незадовільно"
        FROM "Група" g
        LEFT JOIN "Студент" s ON s."шифр_групи" = g."шифр_групи"
        LEFT JOIN "Отримання_оцінки" oo ON oo."паспорт" = s."паспорт"
        GROUP BY g."шифр_групи", g."назва", g."курс"
        ORDER BY g."курс", g."шифр_групи"
    ''')
    return render_template("r1.html", rows=rows)


@app.route("/reports/r2")
def r2():
    """Навантаження викладачів"""
    rows = qry('''
        SELECT o."ПІБ", v."посада", v."ступінь",
               v."назва_кафедри", v."назва_факультету",
               COUNT(DISTINCT vd."код_предмету")  AS "кількість_дисциплін",
               COUNT(DISTINCT vd."шифр_групи")    AS "кількість_груп",
               COUNT(DISTINCT vd."код_предмету") * COUNT(DISTINCT vd."шифр_групи") AS "умовне_навантаження",
               (SELECT COUNT(*) FROM "Викладач" m WHERE m."наставник_паспорт"=v."паспорт") AS "кількість_підопічних"
        FROM "Викладач" v
        JOIN "Особа" o ON o."паспорт" = v."паспорт"
        LEFT JOIN "Викладає" vd ON vd."паспорт" = v."паспорт"
        GROUP BY o."ПІБ", v."паспорт", v."посада", v."ступінь",
                 v."назва_кафедри", v."назва_факультету"
        ORDER BY "кількість_дисциплін" DESC, o."ПІБ"
    ''')
    return render_template("r2.html", rows=rows)


@app.route("/reports/r3")
def r3():
    """Статистика факультетів"""
    rows = qry('''
        SELECT f."назва_факультету", f."декан",
               COUNT(DISTINCT k."назва_кафедри")  AS "кількість_кафедр",
               COUNT(DISTINCT v."паспорт")         AS "кількість_викладачів",
               COUNT(DISTINCT s."паспорт")         AS "кількість_студентів",
               ROUND(
                   CAST(COUNT(DISTINCT s."паспорт") AS NUMERIC) /
                   NULLIF(COUNT(DISTINCT v."паспорт"), 0), 2
               ) AS "студентів_на_викладача"
        FROM "Факультет" f
        LEFT JOIN "Кафедра" k ON k."назва_факультету" = f."назва_факультету"
        LEFT JOIN "Викладач" v ON v."назва_факультету" = f."назва_факультету"
        LEFT JOIN "Група" g ON TRUE
        LEFT JOIN "Студент" s ON s."шифр_групи" = g."шифр_групи"
            AND EXISTS (
                SELECT 1 FROM "Викладає" vd2
                WHERE vd2."шифр_групи" = g."шифр_групи"
                  AND vd2."паспорт" IN (
                      SELECT "паспорт" FROM "Викладач" WHERE "назва_факультету"=f."назва_факультету"
                  )
            )
        GROUP BY f."назва_факультету", f."декан"
        ORDER BY f."назва_факультету"
    ''')
    return render_template("r3.html", rows=rows)


@app.route("/reports/r4")
def r4():
    """Рейтинг студентів з детальними оцінками"""
    rows = qry('''
        SELECT o."ПІБ", s."шифр_групи", s."рік_вступу",
               z."серія_номер",
               COUNT(oo."оцінка")               AS "складено_іспитів",
               ROUND(AVG(oo."оцінка"), 2)        AS "середній_бал",
               SUM(oo."оцінка")                  AS "сума_балів",
               MAX(oo."оцінка")                  AS "найвища_оцінка",
               MIN(oo."оцінка")                  AS "найнижча_оцінка",
               MAX(oo."оцінка") - MIN(oo."оцінка") AS "розкид_оцінок",
               RANK() OVER (ORDER BY AVG(oo."оцінка") DESC NULLS LAST) AS "рейтинг"
        FROM "Студент" s
        JOIN "Особа" o ON o."паспорт" = s."паспорт"
        LEFT JOIN "Отримання_оцінки" oo ON oo."паспорт" = s."паспорт"
        LEFT JOIN "Залікова_книжка" z ON z."паспорт_студента" = s."паспорт"
        GROUP BY o."ПІБ", s."паспорт", s."шифр_групи", s."рік_вступу", z."серія_номер"
        ORDER BY "рейтинг"
    ''')
    return render_template("r4.html", rows=rows)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
