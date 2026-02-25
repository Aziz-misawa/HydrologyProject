from flask import Flask, request, render_template_string, url_for
import math
import matplotlib.pyplot as plt
import numpy as np
import os

app = Flask(__name__)

# إعداد مجلد الصور ليكون متوافقاً مع الرفع السحابي
PLOT_FOLDER = os.path.join('static', 'plots')
if not os.path.exists(PLOT_FOLDER):
    os.makedirs(PLOT_FOLDER)

# مراجع هندسية موثقة لمنطقة جدة (أطلس الأمطار السعودي)
JEDDAH_REFERENCE = {
    "C": {
        "أسطح خرسانية/إسفلت (جدة)": 0.90,
        "مناطق سكنية (أبحر الشمالية)": 0.70,
        "حدائق ومنتزهات": 0.25
    },
    "n": {
        "قناة خرسانية ناعمة": 0.013,
        "قناة ترابية (مجرى سيل)": 0.025,
        "أنابيب تصريف PVC": 0.011
    }
}

def analyze_logic(selected, value):
    """تحليل منطقي للنتائج بناءً على المعايير الهيدرولوجية"""
    if selected == "runoff":
        if value > 10: return "تحليل: تدفق مرتفع جداً. منطقة الدراسة قد تتعرض لمخاطر تجمع مياه، يوصى بعبارات صندوقية ضخمة."
        return "تحليل: تدفق ضمن الحدود التصميمية للقنوات المفتوحة المتوسطة."
    elif selected == "manning":
        if value < 0.6: return "تحذير: سرعة التدفق منخفضة (Low Velocity)، قد يحدث ترسب للعوالق داخل القناة."
        return "تحليل: سرعة تدفق مثالية تحقق شرط التنظيف الذاتي (Self-cleansing)."
    return "تم تحليل النتيجة بناءً على المعايير الهيدرولوجية المعتمدة."

def generate_h_plot(f0, fc, k, max_t, plot_filename):
    """توليد منحنى هورتون للتسرب"""
    t_values = np.linspace(0, max_t if max_t > 0 else 5, 100)
    f_values = [fc + (f0 - fc) * (math.exp(-k * t)) for t in t_values]
    plt.figure(figsize=(8, 4))
    plt.plot(t_values, f_values, label='معدل التسرب f(t)', color='#3498db', linewidth=2)
    plt.axhline(fc, color='#e74c3c', linestyle='--', label='الحد النهائي fc')
    plt.title("Horton's Infiltration Curve Analysis")
    plt.xlabel('Time (hr)')
    plt.ylabel('Rate (mm/hr)')
    plt.grid(True, alpha=0.2)
    plt.legend()
    plt.savefig(os.path.join(PLOT_FOLDER, plot_filename))
    plt.close()
    return plot_filename

@app.route("/", methods=["GET", "POST"])
def index():
    selected = request.form.get("equation", "runoff")
    result = ""
    logic_note = ""
    plot_url = None

    formulas = {
        "runoff": "Q = (C × I × A) / 360",
        "manning": "Q = (1/n) × A × R^(2/3) × S^(1/2)",
        "infiltration": "f(t) = fc + (f0 - fc)e^(-kt)",
        "groundwater": "Q = K × A × (dh/dL)"
    }

    if request.method == "POST" and "calc" in request.form:
        try:
            if selected == "runoff":
                C, I, A = float(request.form["C"]), float(request.form["I"]), float(request.form["A"])
                # حساب التدفق (Q) بالمتر المكعب/ثانية
                val = (C * I * A) / 360 
                result = f"التدفق التصميمي (Q) = {val:.3f} m³/s"
                logic_note = analyze_logic(selected, val)
            
            elif selected == "manning":
                n, R, S, Am = float(request.form["n"]), float(request.form["R"]), float(request.form["S"]), float(request.form["Am"])
                val = (1/n) * Am * (R**(2/3)) * (S**0.5)
                result = f"معدل التصرف (Q) = {val:.3f} m³/s"
                logic_note = analyze_logic(selected, val)

            elif selected == "infiltration":
                f0, fc, k, t = float(request.form["f0"]), float(request.form["fc"]), float(request.form["k"]), float(request.form["t"])
                val = fc + (f0 - fc) * (math.exp(-k * t))
                result = f"معدل التسرب اللحظي = {val:.2f} mm/hr"
                logic_note = analyze_logic(selected, val)
                p_name = f"plot_{os.urandom(3).hex()}.png"
                plot_url = generate_h_plot(f0, fc, k, t*2 if t>0 else 5, p_name)

            elif selected == "groundwater":
                K, Ag, dh, L = float(request.form["K"]), float(request.form["Ag"]), float(request.form["dh"]), float(request.form["L"])
                val = K * Ag * (dh/L)
                result = f"تدفق المياه الجوفية = {val:.4f} m³/s"
                logic_note = "تم الحساب بناءً على قانون دارسي للأوساط المسامية."

        except Exception as e:
            result = "خطأ: يرجى التأكد من إدخال قيم رقمية صحيحة."

    html = """
    <!DOCTYPE html>
    <html dir="rtl" lang="ar">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>المستشار الهيدرولوجي - شمال جدة</title>
        <style>
            :root { --main: #2c3e50; --blue: #3498db; --green: #27ae60; }
            body { font-family: 'Segoe UI', sans-serif; background: #f4f7f6; margin: 0; padding: 15px; }
            .card { max-width: 800px; margin: auto; background: white; padding: 25px; border-radius: 15px; box-shadow: 0 5px 25px rgba(0,0,0,0.1); border-top: 6px solid var(--blue); }
            .header-case { background: var(--main); color: white; padding: 15px; border-radius: 10px; text-align: center; margin-bottom: 20px; }
            .btn-case { background: #e67e22; color: white; padding: 12px; border: none; border-radius: 8px; cursor: pointer; width: 100%; font-weight: bold; margin-bottom: 15px; }
            .input-group { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-top: 15px; }
            @media (max-width: 500px) { .input-group { grid-template-columns: 1fr; } }
            input, select { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 8px; box-sizing: border-box; }
            .calc-btn { width: 100%; padding: 15px; background: var(--blue); color: white; border: none; border-radius: 8px; font-size: 18px; margin-top: 20px; cursor: pointer; }
            .res-area { margin-top: 25px; padding: 20px; background: #eef9f2; border-right: 6px solid var(--green); border-radius: 8px; }
            .logic { background: white; padding: 8px; margin-top: 10px; border-radius: 5px; border: 1px solid #d4edda; font-size: 14px; }
            .formula { display: block; text-align: center; background: #e1f5fe; color: #0288d1; padding: 10px; border-radius: 5px; font-family: monospace; margin: 10px 0; }
        </style>
        <script>
            function loadJeddah() {
                document.getElementsByName('C')[0].value = 0.70;
                document.getElementsByName('I')[0].value = 45.5;
                document.getElementsByName('A')[0].value = 100; // مساحة 100 هكتار كمثال
                alert("تم تحميل بيانات أمانة جدة لحي أبحر الشمالية (تكرار 10 سنوات)");
            }
        </script>
    </head>
    <body>
        <div class="card">
            <div class="header-case">
                <h1>نظام التحليل الهيدرولوجي</h1>
                <p>تطبيق بحث التخرج: منطقة شمال جدة</p>
            </div>

            <button type="button" class="btn-case" onclick="loadJeddah()">📍 تطبيق دراسة حالة حقيقية (شمال جدة)</button>

            <form method="post">
                <label>اختر نوع النظام:</label>
                <select name="equation" onchange="this.form.submit()">
                    <option value="runoff" {{ 'selected' if selected=='runoff' }}>الجريان السطحي (Rational Method)</option>
                    <option value="manning" {{ 'selected' if selected=='manning' }}>القنوات المفتوحة (Manning)</option>
                    <option value="infiltration" {{ 'selected' if selected=='infiltration' }}>تحليل التسرب (Horton)</option>
                    <option value="groundwater" {{ 'selected' if selected=='groundwater' }}>المياه الجوفية (Darcy)</option>
                </select>

                <div class="formula">{{ formulas[selected] }}</div>

                <div class="input-group">
                    {% if selected == 'runoff' %}
                        <div><label>C (معامل الجريان):</label><input name="C" type="number" step="any" required></div>
                        <div><label>I (شدة المطر) [mm/hr]:</label><input name="I" type="number" step="any" required></div>
                        <div style="grid-column: 1 / -1;"><label>A (المساحة) [هكتار]:</label><input name="A" type="number" step="any" required></div>
                    {% elif selected == 'manning' %}
                        <div><label>n (الخشونة):</label><input name="n" type="number" step="any" required></div>
                        <div><label>R (نصف القطر) [m]:</label><input name="R" type="number" step="any" required></div>
                        <div><label>S (الميل) [m/m]:</label><input name="S" type="number" step="any" required></div>
                        <div><label>A (المقطع) [m²]:</label><input name="Am" type="number" step="any" required></div>
                    {% elif selected == 'infiltration' %}
                        <div><label>f0 (ابتدائي):</label><input name="f0" type="number" step="any" required></div>
                        <div><label>fc (نهائي):</label><input name="fc" type="number" step="any" required></div>
                        <div><label>k (ثابت):</label><input name="k" type="number" step="any" required></div>
                        <div><label>t (الزمن):</label><input name="t" type="number" step="any" required></div>
                    {% elif selected == 'groundwater' %}
                        <div><label>K (الموصلية):</label><input name="K" type="number" step="any" required></div>
                        <div><label>Ag (المساحة):</label><input name="Ag" type="number" step="any" required></div>
                        <div><label>dh (الفرق):</label><input name="dh" type="number" step="any" required></div>
                        <div><label>L (المسافة):</label><input name="L" type="number" step="any" required></div>
                    {% endif %}
                </div>

                <button type="submit" name="calc" class="calc-btn">حساب وتحليل البيانات</button>
            </form>

            {% if result %}
            <div class="res-area">
                <div style="font-size: 20px; font-weight: bold; color: var(--green);">{{ result }}</div>
                <div class="logic"><b>💡 الملاحظة الهندسية:</b> {{ logic_note }}</div>
            </div>
            {% endif %}

            {% if plot_url %}
            <div style="margin-top:20px; text-align:center;">
                <img src="{{ url_for('static', filename='plots/' + plot_url) }}" style="max-width:100%; border-radius:10px;">
            </div>
            {% endif %}
        </div>
    </body>
    </html>
    """
    return render_template_string(html, selected=selected, result=result, plot_url=plot_url, refs=JEDDAH_REFERENCE, formulas=formulas, logic_note=logic_note)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
