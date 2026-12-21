import os
import io
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

def generate_ckd_pdf_report(prediction_record, clinician_name="Registered User"):
    """
    Generates a high-quality clinical diagnostic PDF report for a CKD prediction.
    Returns a BytesIO stream of the PDF.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    
    # Custom Brand Styles
    navy = colors.HexColor('#0f172a')
    royal_blue = colors.HexColor('#1d4ed8')
    teal = colors.HexColor('#0d9488')
    light_bg = colors.HexColor('#f8fafc')
    gray_text = colors.HexColor('#64748b')
    border_color = colors.HexColor('#cbd5e1')

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=navy,
        spaceAfter=4
    )

    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=gray_text,
        spaceAfter=12
    )

    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        textColor=royal_blue,
        spaceBefore=10,
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#334155')
    )

    body_bold = ParagraphStyle(
        'BodyBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=13,
        textColor=navy
    )

    elements = []

    # 1. Header Banner
    header_data = [
        [
            Paragraph("<b>KIDNEY HEALTH SCREENING REPORT</b><br/><font size=8 color='#64748b'>CHRONIC KIDNEY DISEASE RISK ASSESSMENT SUMMARY</font>", body_bold),
            Paragraph(f"<b>Report ID:</b> REP-{prediction_record.get('id', 0):05d}<br/><b>Date:</b> {datetime.now().strftime('%d %b %Y, %I:%M %p')}", body_style)
        ]
    ]
    t_header = Table(header_data, colWidths=[4.2*inch, 3.0*inch])
    t_header.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(t_header)
    elements.append(HRFlowable(width="100%", thickness=2, color=royal_blue, spaceBefore=4, spaceAfter=12))

    # 2. Patient Demographics Card
    patient_info = [
        [Paragraph("<b>Patient Name:</b>", body_bold), Paragraph(str(prediction_record.get('patient_name', 'N/A')), body_style),
         Paragraph("<b>Patient ID:</b>", body_bold), Paragraph(str(prediction_record.get('patient_id', 'N/A')), body_style)],
        [Paragraph("<b>Age / Gender:</b>", body_bold), Paragraph(f"{prediction_record.get('patient_age')} Yrs / {prediction_record.get('patient_gender')}", body_style),
         Paragraph("<b>Reviewed By:</b>", body_bold), Paragraph(clinician_name, body_style)],
        [Paragraph("<b>Screening Date:</b>", body_bold), Paragraph(str(prediction_record.get('created_at', datetime.now().strftime('%Y-%m-%d'))), body_style),
         Paragraph("<b>Report Type:</b>", body_bold), Paragraph("AI-Assisted Renal Screening", body_style)]
    ]
    t_patient = Table(patient_info, colWidths=[1.6*inch, 2.0*inch, 1.6*inch, 2.0*inch])
    t_patient.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), light_bg),
        ('BOX', (0,0), (-1,-1), 1, border_color),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(t_patient)
    elements.append(Spacer(1, 14))

    # 3. Screening Result Callout Box
    is_ckd = prediction_record.get('ckd_prediction') == 1
    prob = float(prediction_record.get('ckd_probability', 0.0)) * 100
    risk_level = prediction_record.get('risk_level', 'Unknown')
    
    if is_ckd:
        box_bg = colors.HexColor('#fef2f2')
        box_border = colors.HexColor('#ef4444')
        verdict_color = "#b91c1c"
        verdict_title = "SCREENING RESULT: CKD DETECTED"
        verdict_desc = f"Based on the submitted clinical parameters, the estimated CKD risk probability is <b>{prob:.1f}%</b>. Consultation with a qualified physician or nephrologist for confirmatory lab testing is recommended."
    else:
        box_bg = colors.HexColor('#f0fdf4')
        box_border = colors.HexColor('#10b981')
        verdict_color = "#047857"
        verdict_title = "SCREENING RESULT: CKD NOT DETECTED"
        verdict_desc = f"Based on the submitted clinical parameters, the estimated CKD risk probability is <b>{prob:.1f}%</b>. Submitted values are largely consistent with normal kidney function; routine annual checkups remain advisable."

    diag_text = f"""
    <font size=13 color='{verdict_color}'><b>{verdict_title}</b></font><br/>
    <font size=9 color='#1e293b'>{verdict_desc}</font><br/>
    <font size=8 color='#64748b'>Risk Category: <b>{risk_level}</b> | Estimated CKD Risk Probability: <b>{prob:.1f}%</b></font>
    """
    diag_box = Table([[Paragraph(diag_text, body_style)]], colWidths=[7.2*inch])
    diag_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), box_bg),
        ('BOX', (0,0), (-1,-1), 1.5, box_border),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
    ]))
    elements.append(diag_box)
    elements.append(Spacer(1, 14))

    # 4. Core Clinical Measurements Table
    elements.append(Paragraph("1. Core Kidney Screening Measurements", section_heading))
    
    hemo_val = float(prediction_record.get('hemo', 0.0))
    sg_val = float(prediction_record.get('sg', 0.0))
    htn_val = str(prediction_record.get('htn', 'no')).capitalize()

    hemo_status = "Normal (12.0 - 17.5 g/dL)" if 12.0 <= hemo_val <= 17.5 else ("Low / Anemic" if hemo_val < 12.0 else "Elevated")
    sg_status = "Normal (1.015 - 1.025)" if 1.015 <= sg_val <= 1.025 else ("Low (Dilute)" if sg_val < 1.015 else "Concentrated")
    htn_status = "Present (Elevated Risk)" if htn_val.lower() == 'yes' else "Absent (Normal)"

    biomarkers_data = [
        [Paragraph("<b>Parameter</b>", body_bold),
         Paragraph("<b>Observed Value</b>", body_bold),
         Paragraph("<b>Reference Range</b>", body_bold),
         Paragraph("<b>Clinical Note</b>", body_bold)],
        [Paragraph("Hemoglobin", body_style),
         Paragraph(f"<b>{hemo_val} g/dL</b>", body_style),
         Paragraph("12.0 - 17.5 g/dL", body_style),
         Paragraph(hemo_status, body_style)],
        [Paragraph("Urine Specific Gravity", body_style),
         Paragraph(f"<b>{sg_val:.3f}</b>", body_style),
         Paragraph("1.015 - 1.025", body_style),
         Paragraph(sg_status, body_style)],
        [Paragraph("Hypertension", body_style),
         Paragraph(f"<b>{htn_val}</b>", body_style),
         Paragraph("No", body_style),
         Paragraph(htn_status, body_style)],
    ]
    t_biomarkers = Table(biomarkers_data, colWidths=[2.0*inch, 1.5*inch, 1.7*inch, 2.0*inch])
    t_biomarkers.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e2e8f0')),
        ('BOX', (0,0), (-1,-1), 1, border_color),
        ('INNERGRID', (0,0), (-1,-1), 0.5, border_color),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(t_biomarkers)
    elements.append(Spacer(1, 14))

    # 5. Key Influencing Parameters Table
    shap_data = prediction_record.get('shap_contributions', {})
    if isinstance(shap_data, dict) and shap_data:
        elements.append(Paragraph("2. Key Patient Parameters Influencing the Result", section_heading))
        shap_rows = [
            [Paragraph("<b>Clinical Parameter</b>", body_bold),
             Paragraph("<b>Observed Impact</b>", body_bold),
             Paragraph("<b>Clinical Context</b>", body_bold)]
        ]
        feat_explanations = {
            'hemo': ("Hemoglobin", "Reflects red blood cell levels supported by healthy kidney hormone production."),
            'sg': ("Urine Specific Gravity", "Reflects how effectively kidney tubules concentrate urine."),
            'htn': ("Hypertension", "Elevated blood pressure places extra strain on kidney blood vessels."),
            'sc': ("Serum Creatinine", "Waste product filtered by the kidneys; elevated levels indicate reduced filtration."),
            'bu': ("Blood Urea", "Nitrogenous waste cleared by kidneys; rises when kidney filtering slows."),
            'al': ("Urine Albumin", "Protein leakage in urine is an early sign of kidney filter stress."),
            'su': ("Urine Sugar", "Presence of glucose in urine may reflect metabolic strain."),
            'bgr': ("Blood Glucose", "Elevated blood sugar can damage kidney blood vessels over time."),
            'bp': ("Blood Pressure", "Elevated arterial pressure increases glomerular workload."),
            'dm': ("Diabetes Mellitus", "Diabetes is one of the primary risk factors for chronic kidney changes."),
            'sod': ("Sodium", "Electrolyte balance maintained by kidney filtration."),
            'pot': ("Potassium", "Essential mineral regulated by renal excretion."),
            'pe': ("Pedal Edema", "Fluid retention in ankles or feet can accompany reduced renal filtration."),
            'ane': ("Anemia", "Lower red blood cell counts can accompany reduced kidney function."),
            'age': ("Age", "Kidney filtration capacity naturally changes over time.")
        }
        sorted_feats = sorted(shap_data.items(), key=lambda kv: abs(float(kv[1])), reverse=True)[:5]
        for feat, s_val in sorted_feats:
            s_val = float(s_val)
            title, exp = feat_explanations.get(feat, (feat.upper(), "Contributing clinical indicator."))
            direction = "<font color='#b91c1c'><b>Increases Risk</b></font>" if s_val > 0 else "<font color='#047857'><b>Within Healthy Range</b></font>"
            shap_rows.append([
                Paragraph(title, body_style),
                Paragraph(direction, body_style),
                Paragraph(exp, body_style)
            ])
        t_shap = Table(shap_rows, colWidths=[1.8*inch, 1.7*inch, 3.7*inch])
        t_shap.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e2e8f0')),
            ('BOX', (0,0), (-1,-1), 1, border_color),
            ('INNERGRID', (0,0), (-1,-1), 0.5, border_color),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING', (0,0), (-1,-1), 6),
            ('RIGHTPADDING', (0,0), (-1,-1), 6),
        ]))
        elements.append(t_shap)
    elements.append(Spacer(1, 14))

    # 6. Additional Laboratory Markers (if provided)
    addl = prediction_record.get('additional_features', {})
    if isinstance(addl, dict) and any(v for v in addl.values()):
        elements.append(Paragraph("3. Secondary Clinical Lab Markers Stored in Patient Profile", section_heading))
        addl_items = []
        labels = {
            'bp': ('Blood Pressure', 'mm Hg', '120/80'),
            'bgr': ('Blood Glucose (Rand)', 'mgs/dl', '70-140'),
            'bu': ('Blood Urea', 'mgs/dl', '10-50'),
            'sc': ('Serum Creatinine', 'mgs/dl', '0.6-1.2'),
            'sod': ('Sodium', 'mEq/L', '135-145'),
            'pot': ('Potassium', 'mEq/L', '3.5-5.0'),
            'pcv': ('Packed Cell Volume', '%', '40-52'),
            'wc': ('White Blood Cells', 'cells/cumm', '4000-11000'),
            'rc': ('Red Blood Cells', 'mil/cmm', '4.2-5.9'),
            'al': ('Albumin', 'scale 0-5', '0'),
            'su': ('Sugar', 'scale 0-5', '0'),
            'dm': ('Diabetes Mellitus', 'status', 'No'),
            'pe': ('Pedal Edema', 'status', 'No'),
            'ane': ('Anemia', 'status', 'No')
        }
        sub_rows = [[Paragraph("<b>Marker</b>", body_bold), Paragraph("<b>Value</b>", body_bold), Paragraph("<b>Ref Range</b>", body_bold),
                     Paragraph("<b>Marker</b>", body_bold), Paragraph("<b>Value</b>", body_bold), Paragraph("<b>Ref Range</b>", body_bold)]]
        
        chunk = []
        for k, v in addl.items():
            if k in labels and v not in [None, '', 'None']:
                name, unit, ref = labels[k]
                chunk.append((name, f"{v} {unit}", ref))

        for i in range(0, len(chunk), 2):
            col1 = chunk[i]
            col2 = chunk[i+1] if i+1 < len(chunk) else ('-', '-', '-')
            sub_rows.append([
                Paragraph(col1[0], body_style), Paragraph(str(col1[1]), body_style), Paragraph(col1[2], body_style),
                Paragraph(col2[0], body_style), Paragraph(str(col2[1]), body_style), Paragraph(col2[2], body_style)
            ])

        if len(sub_rows) > 1:
            t_addl = Table(sub_rows, colWidths=[1.5*inch, 1.1*inch, 1.0*inch, 1.5*inch, 1.1*inch, 1.0*inch])
            t_addl.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f1f5f9')),
                ('BOX', (0,0), (-1,-1), 1, border_color),
                ('INNERGRID', (0,0), (-1,-1), 0.5, border_color),
                ('TOPPADDING', (0,0), (-1,-1), 4),
                ('BOTTOMPADDING', (0,0), (-1,-1), 4),
                ('LEFTPADDING', (0,0), (-1,-1), 6),
                ('RIGHTPADDING', (0,0), (-1,-1), 6),
            ]))
            elements.append(t_addl)
            elements.append(Spacer(1, 14))

    # 7. Clinical Recommendations & Sign-off Block
    elements.append(Paragraph("4. Recommended Clinical Protocol", section_heading))
    recs = [
        "1. Confirm glomerular filtration rate (eGFR) and 24-hour urinary protein excretion.",
        "2. Strict blood pressure optimization (< 130/80 mmHg) with ACE-inhibitor or ARB as indicated.",
        "3. Dietary review: monitor daily sodium intake and maintain balanced renal nutrition.",
        "4. Follow-up renal ultrasound to assess bilateral renal cortical thickness and parenchymal echogenicity."
    ] if is_ckd else [
        "1. Maintain healthy hydration and balanced dietary electrolyte intake.",
        "2. Annual routine checkup for serum creatinine, urine dipstick, and blood pressure surveillance.",
        "3. Continued adherence to healthy lifestyle and cardiovascular wellness."
    ]
    for r in recs:
        elements.append(Paragraph(r, body_style))

    elements.append(Spacer(1, 18))
    elements.append(HRFlowable(width="100%", thickness=1, color=border_color, spaceBefore=4, spaceAfter=10))

    # Footer Disclaimer & Signoff
    footer_data = [
        [
            Paragraph("<b>Medical Screening Notice:</b><br/>This summary is produced by an AI-assisted health screening tool for informational support only and is not a definitive medical diagnosis. Please consult a qualified physician or nephrologist.", body_style),
            Paragraph("<b>Clinician Review:</b><br/><br/>___________________________<br/>Physician Signature & Date", body_style)
        ]
    ]
    t_footer = Table(footer_data, colWidths=[4.7*inch, 2.5*inch])
    t_footer.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
    ]))
    elements.append(t_footer)

    doc.build(elements)
    buffer.seek(0)
    return buffer
