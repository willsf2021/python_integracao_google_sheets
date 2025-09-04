import os.path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# If modifying these scopes, delete the file token.json.
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

# The ID and range of a sample spreadsheet.
SAMPLE_SPREADSHEET_ID = "1H4aG0Qeb_XciFItZqAhs7e1pGPM2XZfr48ddVLiS3sM"
SAMPLE_RANGE_NAME = "Preço!A1:D285"

CODE_INDEX = 0
PRICE_INDEX = 2
DESC_INDEX = 1 

def extractCodesFromResponse(produtos):
    return {item["codigo"]: item["quantidade"] for item in produtos}

def getLineOfSheets(creds):
    service = build("sheets", "v4", credentials=creds)
    sheet = service.spreadsheets()
    
    resultSheet = (
        sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID, range=SAMPLE_RANGE_NAME)
        .execute()
    )
    return resultSheet['values']

def incrementNPropose(creds):
    service = build("sheets", "v4", credentials=creds)
    sheet = service.spreadsheets()
    numero_proposta_cell = 'E2'
    
    values = (sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID, range=numero_proposta_cell).execute())
    n_proposta = int(values['values'][0][0])
    n_proposta += 1
    
    result = (
        sheet.values().update(spreadsheetId=SAMPLE_SPREADSHEET_ID, range=numero_proposta_cell, valueInputOption="USER_ENTERED", body={'values': [[n_proposta]]})
        .execute()
    )
    return n_proposta
    
def getOpenAiResponse():
    return {
        "cliente": {
            "nome": "Nome do Cliente",
            "email": "cliente@email.com"
        },
        "produtos": [
            {
                "codigo": "SD-4000",
                "descricao": "SIMULADOR ADULTO BISSESUAL COM ÓRGÃOS INTERNOS LUXO",
                "quantidade":  2
            },
            {
                "codigo": "SD-5060/C",
                "descricao": "SISTEMA NERVOSO CENTRAL E PERIFÉRICO",
                "quantidade":  2
            },
            {
                "codigo": "SD-4000/1",
                "descricao": "SIMULADOR ADULTO BIS C/ ORGAOS INTERNO E MODULOS DE FERIDAS",
                "quantidade":  1
            }
        ]
    }

def parsePrice(price_str: str) -> float:
    return float(
        str(price_str)
        .replace('R$ ', '')
        .replace('.', '')
        .replace(',', '.')
    )

def sumTotalPrice(linesOfSheets, codesWithQty: dict):
    total = 0.0
    for line in linesOfSheets:
        code = line[CODE_INDEX]
        if code in codesWithQty:
            qtd = codesWithQty[code]
            preco = parsePrice(line[PRICE_INDEX])
            total += preco * qtd
    return total

def concatenateListOfProducts(linesOfSheets, codesWithQty: dict):
    lines = []
    for line in linesOfSheets:
        code = line[CODE_INDEX]
        if code in codesWithQty:
            qtd = codesWithQty[code]
            preco_unit = parsePrice(line[PRICE_INDEX])
            subtotal = preco_unit * qtd
            desc = line[DESC_INDEX] if len(line) > DESC_INDEX else ""
            lines.append(
                f"{code} - {desc} - Qtd: {qtd} - Unit: R$ {preco_unit:,.2f} - Subtotal: R$ {subtotal:,.2f}"
            )
    return "\n".join(lines)

def main():
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", SCOPES
            )
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())

    try:
        openAiResponse = getOpenAiResponse()

        linesOfSheets = getLineOfSheets(creds)
        codesWithQty = extractCodesFromResponse(openAiResponse["produtos"])
        totalPrice = sumTotalPrice(linesOfSheets, codesWithQty)
        listOfProducts = concatenateListOfProducts(linesOfSheets, codesWithQty)
        nPropose = incrementNPropose(creds)
        
        print("Número da Proposta:", nPropose)
        print("Cliente:", openAiResponse["cliente"]["nome"])
        print("Email:", openAiResponse["cliente"]["email"])
        print("Produtos:\n",listOfProducts)
        print("Valor Total: R$ {:.2f}".format(totalPrice))

    except HttpError as err:
        print(err)


if __name__ == "__main__":
    main()

