from pathlib import Path

from flask import Blueprint, abort, render_template, request, send_from_directory


bp = Blueprint('ESLRS', __name__, url_prefix='/ESLRS')
PDF_FOLDER = Path('C:\\Users\\lhilsge\\OneDrive - Dairy Farmers of America, Inc\\Desktop\\Order Identifier\\OrdersToIdentify\\')


def get_pdf_files():
    if not PDF_FOLDER.is_dir():
        return []

    return sorted(
        (path for path in PDF_FOLDER.iterdir() if path.is_file() and path.suffix.lower() == '.pdf'),
        key=lambda path: path.name.casefold(),
    )


@bp.route('/', methods=['GET', 'POST'])
def index():
    message = ''
    selected_pdf = None
    next_pdf_index = 0
    exhausted = False
    pdf_files = get_pdf_files()

    if request.method == 'POST':
        submitted_index = request.form.get('next_pdf_index', '0')
        if not submitted_index.isdecimal():
            abort(400, description='Invalid PDF index.')

        pdf_index = int(submitted_index)
        if not pdf_files:
            message = 'No PDF files were found in the app/pdfs folder.'
        elif pdf_index >= len(pdf_files):
            message = 'There are no more PDFs to display.'
            exhausted = True
        else:
            selected_pdf = pdf_files[pdf_index].name
            next_pdf_index = pdf_index + 1

    return render_template(
        'ESLRS.html',
        message=message,
        selected_pdf=selected_pdf,
        next_pdf_index=next_pdf_index,
        exhausted=exhausted,
    )


@bp.route('/pdf/<path:filename>')
def serve_pdf(filename):
    if not filename.lower().endswith('.pdf'):
        abort(404)

    return send_from_directory(PDF_FOLDER, filename, mimetype='application/pdf')
