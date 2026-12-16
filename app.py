
import os
import json
import requests
import xml.etree.ElementTree as ET

from datetime import datetime
from flask import Flask, render_template

app = Flask(__name__)


def fetch_xml_data(url):
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return response.text


def parse_xml(xml_string):
    root = ET.fromstring(xml_string)
    currencies = {}

    cube_element = next(
        (
            element for element in root.iter()
            if element.tag.split("}")[-1] == "Cube"
            and "date" in element.attrib
        ),
        None
    )

    date = cube_element.get("date") if cube_element is not None else None

    if cube_element is not None:
        for rate_element in cube_element.iter():

            if rate_element.tag.split("}")[-1] != "Rate":
                continue

            currency_code = rate_element.get("currency")

            try:
                rate = float(rate_element.text)
                multiplier = int(rate_element.get("multiplier", 1))

                currencies[currency_code] = {
                    "rate": rate,
                    "multiplier": multiplier
                }

            except (ValueError, TypeError):
                continue

    return date, currencies


@app.route('/')
def index():
    basedir = os.path.abspath(os.path.dirname(__file__))
    json_path = os.path.join(basedir, 'currency_data.json')

    try:
        with open(json_path, 'r', encoding='utf-8') as json_file:
            currency_data = json.load(json_file)
    except FileNotFoundError:
        currency_data = {}

    url = "https://curs.bnr.ro/nbrfxrates.xml"
    base_flag_url = "https://cdnjs.cloudflare.com/ajax/libs/flag-icon-css/2.9.0/flags/4x3/"

    try:
        xml_data = fetch_xml_data(url)
        date, currency_rates = parse_xml(xml_data)

        formatted_date = (
            datetime.strptime(date, "%Y-%m-%d").strftime("%d-%m-%Y")
            if date else "N/A"
        )

        currency_rates_with_data = {
            code: {**currency_data.get(code, {}), **values}
            for code, values in currency_rates.items()
        }

        return render_template(
            'index.html',
            date=formatted_date,
            currency_rates=currency_rates_with_data,
            base_flag_url=base_flag_url,
            author='SoftDesk'
        )

    except Exception as e:
        app.logger.exception("Error fetching BNR data")
        return f"Error fetching data: {str(e)}", 500


if __name__ == "__main__":
    app.run(debug=True)
