"""Read uploaded files and export spreadsheet-safe CSV."""
import csv
import re
from io import BytesIO, StringIO

import pandas as pd


def read_csv(content, separator, encoding):

    if encoding == "Auto":
        encodings = (
            ["utf-16", "utf-8-sig", "cp1252"]
            if content.startswith((b"\xff\xfe", b"\xfe\xff"))
            else ["utf-8-sig", "cp1252"]
        )
    else:
        encodings = [encoding]

    for selected_encoding in encodings:
        try:
            decoded = content.decode(selected_encoding)
            delimiter = separator

            if delimiter is None:
                try:
                    delimiter = csv.Sniffer().sniff(
                        decoded[:65536],
                        delimiters=",;\t|"
                    ).delimiter
                except csv.Error:
                    delimiter = ","

            header = next(
                csv.reader(
                    StringIO(decoded),
                    delimiter=delimiter
                ),
                []
            )

            if len(header) != len(
                set(name.strip() for name in header)
            ):
                raise ValueError(
                    "Duplicate CSV column names. "
                    "Rename them in the source file."
                )

            data = pd.read_csv(
                BytesIO(content),
                sep=delimiter,
                engine="c",
                encoding=selected_encoding,
                dtype=str,
                keep_default_na=False,
                on_bad_lines="error"
            )

            return data, selected_encoding

        except UnicodeDecodeError:
            continue

    raise ValueError("Unable to decode the CSV file.")


def read_excel(content, sheet_name):

    # Inspect the original header before pandas can rename duplicate fields.
    rows = pd.read_excel(
        header=None,
        io=BytesIO(content),
        sheet_name=sheet_name,
        engine="openpyxl",
        dtype=str,
        keep_default_na=False
    )

    if rows.empty:
        return rows
    header = rows.iloc[0].str.strip()
    if header.duplicated().any():
        raise ValueError("Duplicate Excel column names. Rename them in the worksheet.")
    return rows.iloc[1:].set_axis(header.tolist(), axis=1).reset_index(drop=True)


def safe_csv(data):

    safe = data.copy()

    for col in safe.select_dtypes(
        include=["object", "string"]
    ).columns:

        values = safe[col].astype("string")

        dangerous = values.str.match(
            r"^\s*[=+@-]|^[\t\r\n]",
            na=False
        )

        safe[col] = values.mask(
            dangerous,
            "'" + values
        )

    safe.columns = [
        "'" + str(name)
        if re.match(
            r"^\s*[=+@-]|^[\t\r\n]",
            str(name)
        )
        else name
        for name in safe.columns
    ]

    return safe.to_csv(
        index=False
    ).encode(
        "utf-8-sig"
    )
