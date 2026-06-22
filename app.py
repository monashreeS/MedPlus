from flask import Flask, render_template, request, redirect, session
import mysql.connector

app = Flask(__name__)
app.secret_key = "hospital123"


# ------------------------------
# DATABASE CONNECTION
# ------------------------------
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="monashree@1234", 
        database="hospital_db"
    )


# ------------------------------
# LOGIN
# ------------------------------
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form["username"] == ADMIN_USER and request.form["password"] == ADMIN_PASS:
            session["admin"] = True
            return redirect("/dashboard")
        return "Invalid Login"
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# ------------------------------
# DASHBOARD
# ------------------------------
@app.route("/dashboard")
def dashboard():
    if "admin" not in session:
        return redirect("/")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM Patient")
    total_patients = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM Doctor")
    total_doctors = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM Appointment WHERE appointment_date = CURDATE()")
    todays = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM Billing WHERE payment_status='Unpaid'")
    unpaid = cursor.fetchone()["total"]

    conn.close()
    return render_template("dashboard.html",
                           total_patients=total_patients,
                           total_doctors=total_doctors,
                           todays=todays,
                           unpaid=unpaid)


# ------------------------------
# PATIENT MODULE
# ------------------------------
@app.route("/patients")
def patients_list():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Patient")
    data = cursor.fetchall()
    conn.close()
    return render_template("patients_list.html", patients=data)


@app.route("/patients/add", methods=["GET", "POST"])
def patients_add():
    if request.method == "POST":
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO Patient(pname, age, gender, diagnosis, phone) VALUES(%s,%s,%s,%s,%s)",
                       (request.form["pname"], request.form["age"], request.form["gender"],
                        request.form["diagnosis"], request.form["phone"]))
        conn.commit()
        conn.close()
        return redirect("/patients")
    return render_template("patients_add.html")


@app.route("/patients/edit/<int:id>", methods=["GET", "POST"])
def patients_edit(id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        cursor.execute(
            "UPDATE Patient SET pname=%s, age=%s, gender=%s, diagnosis=%s, phone=%s WHERE p_id=%s",
            (request.form["pname"], request.form["age"], request.form["gender"],
             request.form["diagnosis"], request.form["phone"], id))
        conn.commit()
        conn.close()
        return redirect("/patients")

    cursor.execute("SELECT * FROM Patient WHERE p_id=%s", (id,))
    patient = cursor.fetchone()
    conn.close()
    return render_template("patients_edit.html", patient=patient)


@app.route("/patients/delete/<int:id>")
def patients_delete(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Patient WHERE p_id=%s", (id,))
    conn.commit()
    conn.close()
    return redirect("/patients")


# ------------------------------
# DOCTOR MODULE
# ------------------------------
@app.route("/doctors")
def doctors_list():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Doctor")
    data = cursor.fetchall()
    conn.close()
    return render_template("doctors_list.html", doctors=data)


@app.route("/doctors/add", methods=["GET", "POST"])
def doctors_add():
    if request.method == "POST":
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO Doctor(dname, specialization, doc_phone) VALUES(%s,%s,%s)",
                       (request.form["dname"], request.form["specialization"], request.form["doc_phone"]))
        conn.commit()
        conn.close()
        return redirect("/doctors")
    return render_template("doctors_add.html")


@app.route("/doctors/edit/<int:id>", methods=["GET", "POST"])
def doctors_edit(id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        cursor.execute("UPDATE Doctor SET dname=%s, specialization=%s, doc_phone=%s WHERE d_id=%s",
                       (request.form["dname"], request.form["specialization"],
                        request.form["doc_phone"], id))
        conn.commit()
        conn.close()
        return redirect("/doctors")

    cursor.execute("SELECT * FROM Doctor WHERE d_id=%s", (id,))
    doctor = cursor.fetchone()
    conn.close()
    return render_template("doctors_edit.html", doctor=doctor)


@app.route("/doctors/delete/<int:id>")
def doctors_delete(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Doctor WHERE d_id=%s", (id,))
    conn.commit()
    conn.close()
    return redirect("/doctors")


# ------------------------------
# APPOINTMENT MODULE
# ------------------------------
@app.route("/appointments")
def appointments_list():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT a.appointment_id, p.pname, d.dname, a.appointment_date, a.appointment_time
        FROM Appointment a
        JOIN Patient p ON a.p_id = p.p_id
        JOIN Doctor d ON a.d_id = d.d_id
    """)
    data = cursor.fetchall()
    conn.close()
    return render_template("appointments_list.html", appointments=data)


@app.route("/appointments/add", methods=["GET", "POST"])
def appointments_add():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Patient")
    patients = cursor.fetchall()

    cursor.execute("SELECT * FROM Doctor")
    doctors = cursor.fetchall()

    if request.method == "POST":
        cursor.execute(
            "INSERT INTO Appointment(p_id, d_id, appointment_date, appointment_time) VALUES(%s,%s,%s,%s)",
            (request.form["p_id"], request.form["d_id"], request.form["date"], request.form["time"])
        )
        conn.commit()
        conn.close()
        return redirect("/appointments")

    conn.close()
    return render_template("appointments_add.html", patients=patients, doctors=doctors)


@app.route("/appointments/delete/<int:id>")
def appointments_delete(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Appointment WHERE appointment_id=%s", (id,))
    conn.commit()
    conn.close()
    return redirect("/appointments")


# ------------------------------
# BILLING MODULE
# ------------------------------
@app.route("/billing")
def billing_list():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT b.bill_id, p.pname, b.total_amount, b.payment_status
        FROM Billing b
        JOIN Patient p ON b.p_id = p.p_id
    """)
    data = cursor.fetchall()
    conn.close()
    return render_template("billing_list.html", billing=data)


@app.route("/billing/add", methods=["GET", "POST"])
def billing_add():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Patient")
    patients = cursor.fetchall()

    if request.method == "POST":
        cursor.execute("INSERT INTO Billing(p_id, total_amount, payment_status) VALUES(%s,%s,%s)",
                       (request.form["p_id"], request.form["total_amount"], request.form["payment_status"]))
        conn.commit()
        conn.close()
        return redirect("/billing")

    conn.close()
    return render_template("billing_add.html", patients=patients)


@app.route("/billing/edit/<int:id>", methods=["GET", "POST"])
def billing_edit(id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        cursor.execute("UPDATE Billing SET total_amount=%s, payment_status=%s WHERE bill_id=%s",
                       (request.form["total_amount"], request.form["payment_status"], id))
        conn.commit()
        conn.close()
        return redirect("/billing")

    cursor.execute("SELECT * FROM Billing WHERE bill_id=%s", (id,))
    bill = cursor.fetchone()
    conn.close()
    return render_template("billing_edit.html", bill=bill)


@app.route("/billing/delete/<int:id>")
def billing_delete(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Billing WHERE bill_id=%s", (id,))
    conn.commit()
    conn.close()
    return redirect("/billing")

@app.route("/prescriptions")
def prescriptions_list():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT pr.prs_id, p.pname, d.dname, pr.medicine_name, pr.tests 
        FROM Prescription pr
        JOIN Patient p ON pr.p_id = p.p_id
        JOIN Doctor d ON pr.d_id = d.d_id
    """)
    data = cursor.fetchall()
    conn.close()
    return render_template("prescriptions_list.html", prescriptions=data)


@app.route("/prescriptions/add", methods=["GET", "POST"])
def prescriptions_add():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Patient")
    patients = cursor.fetchall()

    cursor.execute("SELECT * FROM Doctor")
    doctors = cursor.fetchall()

    if request.method == "POST":
        cursor.execute("""
            INSERT INTO Prescription(p_id, d_id, medicine_name, tests)
            VALUES(%s, %s, %s, %s)
        """, (request.form["p_id"], request.form["d_id"],
              request.form["medicine_name"], request.form["tests"]))
        conn.commit()
        conn.close()
        return redirect("/prescriptions")

    conn.close()
    return render_template("prescriptions_add.html",
                           patients=patients, doctors=doctors)

# -------- EDIT Prescription -------- #
@app.route("/prescriptions/edit/<int:id>", methods=["GET", "POST"])
def prescriptions_edit(id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Patient")
    patients = cursor.fetchall()

    cursor.execute("SELECT * FROM Doctor")
    doctors = cursor.fetchall()

    cursor.execute("SELECT * FROM Prescription WHERE prs_id=%s", (id,))
    pres = cursor.fetchone()

    if request.method == "POST":
        cursor.execute("""
            UPDATE Prescription 
            SET p_id=%s, d_id=%s, medicine_name=%s, tests=%s
            WHERE prs_id=%s
        """,
        (request.form["p_id"], request.form["d_id"],
         request.form["medicine"], request.form["tests"], id)
        )

        conn.commit()
        conn.close()
        return redirect("/prescriptions")

    conn.close()
    return render_template("prescriptions_edit.html",
                           pres=pres,
                           patients=patients,
                           doctors=doctors)


# -------- DELETE Prescription -------- #
@app.route("/prescriptions/delete/<int:id>")
def prescriptions_delete(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Prescription WHERE prs_id=%s", (id,))
    conn.commit()
    conn.close()
    return redirect("/prescriptions")

@app.route("/appointments/edit/<int:id>", methods=["GET", "POST"])
def appointments_edit(id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Patient")
    patients = cursor.fetchall()

    cursor.execute("SELECT * FROM Doctor")
    doctors = cursor.fetchall()

    if request.method == "POST":
        cursor.execute(
            "UPDATE Appointment SET p_id=%s, d_id=%s, appointment_date=%s, appointment_time=%s WHERE appointment_id=%s",
            (request.form["p_id"], request.form["d_id"], request.form["date"], request.form["time"], id)
        )
        conn.commit()
        conn.close()
        return redirect("/appointments")

    cursor.execute("SELECT * FROM Appointment WHERE appointment_id=%s", (id,))
    appointment = cursor.fetchone()
    conn.close()

    return render_template("appointments_edit.html",
                           appointment=appointment,
                           patients=patients,
                           doctors=doctors)


# ------------------------------
# RUN SERVER
# ------------------------------
if __name__ == "__main__":
    app.run(debug=True)
