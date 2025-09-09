from __future__ import print_function
from googleapiclient.discovery import build
from google.oauth2 import service_account
import pandas as pd
from tkinter import Tk, filedialog, messagebox, simpledialog
import sys
# pd.set_option('future.no_silent_downcasting', True)
from fuzzywuzzy import process
import os
import glob


# Set options to display all columns and rows
pd.set_option('display.max_columns', None)  # Show all columns
pd.set_option('display.max_rows', None)     # Show all rows
pd.set_option('display.width', None)        # Disable line wrapping
pd.set_option('display.max_colwidth', None) # Show full content of each column


# Category mapping with predefined keywords
category_mapping = {
    "Groceries": ["GROCERY","TROPICAL FOODS", "WOLLASTON'S", "TRADER JOE", "STAR MARKET", "WHOLEFDS", "STOP & SHOP"],
    "Fun": ["SYMPHONY MARKET", "GONG CHA", "AMC", "T J MAXX", "DUNKIN",
             "HOUSE OF SPORTS", "COFFE", "WINE", "NUTS FACTORY", "UBER *TRIP", "COLLEGE CONVENIENCE"],
    "Quick Food": ["PANERA","BLAZE","Subway","CHIPOTLE", "JEFE", "BOSTON HALAL", "IGGY'S", "CAVA", "POKEWORKS", 
                   "PLAYA", "MA MAGOOS", "honeygrow", "GY.RO SCOPE"],
    "Eating Out": ["MATILDA RI", "ZAAKI", "PANZA RESTAURANT", "BB.Q CHICKEN", "CAPO",
                   "SHAKE SHACK", "AVANA SUSHI", "EARLS", "BAR TACO", "CAFE LUNA", "SARMA",
                   "MARIEL", "UBER *EATS"],
    "Living": ["AMAZON", "MBTA", "TARGET"],
    "Health": ["CVS/PHARMACY", "NURX.CO"]
}

# Flatten the mapping to a keyword-to-category dictionary
keyword_to_category = {kw: cat for cat, keywords in category_mapping.items() for kw in keywords}

# Define class for each row
class PersonalFinanceRow:
    def __init__(self, date, item_descrip, amount, sheet):
        self.date = int(date)
        self.item_descrip = item_descrip
        if isinstance(amount, float):
            self.amount = amount
        else:
            if (amount[3:][3:-1]) == "-":
                self.amount = 0.0
            else:
                self.amount = float(amount[3:-1])
        self.sheet = sheet
    
    # Function to categorize the item description
    def categorize_description(self):
        # category_mapping = {
        #     # Groceries
        #     "TROPICAL FOODS": "Groceries",
        #     "WOLLASTON'S": "Groceries",
        #     "TRADER JOE": "Groceries",
        #     "STAR MARKET": "Groceries",
        #     "WHOLEFDS": "Groceries",

        #     # Fun
        #     "SYMPHONY MARKET": "Fun",
        #     "FIV*GONG CHA": "Fun",
        #     "SQ *SCOOP DECK": "Fun",
        #     "AMC": "Fun",
        #     "PARZIALES BAKERY": "Fun",
        #     "T J MAXX": "Fun",
        #     "TIKTOK MERCHANT CENTRE": "Fun",
        #     "DUNKIN": "Fun",
        #     "HOUSE OF SPORTS": "Fun",
        #     "SQ *BLANK STREET COFFE": "Eating Out",
        #     "BROTHER S WINE & SPIRI": "Eating Out",
        #     "TIKTOK": "Fun",
        #     "NUTS FACTORY": "Fun",

        #     # Quick Food
        #     "CHIPOTLE": "Quick Food",
        #     "JEFE": "Quick Food",
        #     "BOSTON HALAL": "Quick Food",
        #     "IGGY'S": "Quick Food",
        #     "CAVA": "Quick Food",

        #     # Eating Out
        #     "SQ *MATILDA RI": "Eating Out",
        #     "ZAAKI": "Eating Out",
        #     "PANZA RESTAURANT": "Eating Out",
        #     "TST* BB.Q CHICKEN": "Eating Out",
        #     "TST* CAPO SOUTH BOSTON": "Eating Out",
        #     "CAPO": "Eating Out",
        #     "SHAKE SHACK": "Eating Out",
        #     "AVANA SUSHI": "Eating Out",
        #     "SQ *EARLS": "Eating Out",
        #     "BAR TACO": "Eating Out",
        #     "TST*CAFE LUNA": "Eating Out",
        #     "TST*SARMA RESTAURANT": "Eating Out",
        #     "POKEWORKS": "Eating Out",
        #     "MA MAGOOS": "Eating Out",
        #     "OLO*120 honeygrow": "Eating Out",
        #     "PLAYA BOWLS": "Eating Out",
        #     "TST*MARIEL": "Eating Out",

        #     # Living
        #     "AMAZON": "Living",
        #     "MBTA": "Living",
        #     "TARGET": "Living", 
        #     "UBER *TRIP": "Living",
        #     "UBER *EATS": "Living",

        #     # Health
        #     "CVS/PHARMACY": "Health",
        #     "NURX.CO": "Health"
        # }

        # # Find the appropriate category for the description
        # for keyword, category in category_mapping.items():
        #     if keyword in self.item_descrip:
        #         return category
        
        # Find the closest match using fuzzy matching
        best_match, score = process.extractOne(self.item_descrip.upper(), keyword_to_category.keys())
        if score >= 70:  # Threshold to accept matches (can be adjusted)
            return keyword_to_category[best_match]

        return ''
    
    # Function to determine the importance of each transaction
    def categorize_importance(self):
        important_items = {
            "Work": "Essential",
            "Living": "Essential",
            "Groceries": "Essential",
            "Quick Food": "Have to Have",
            "Eating Out": "Nice to Have",
            "Fun": "Nice to Have",
            "Health": "Essential",
            "Misc.": "Nice to Have"
        }

        category = self.categorize_description()
        return important_items.get(category, "")
                
        
    def to_list(self):
        # Call categorize_description to get the category for the item description
        category = self.categorize_description()
        importance = self.categorize_importance()
        return [self.date, self.item_descrip, category, self.amount, importance]

# Define a class to handle capital one data processing
class ExpenseProcessor:
    
    # List to store transactions from the CSV file
    transactions_list = []

    def __init__(self):
        # self.csv_file_path = r"C:\Users\govil\Downloads\2024-07-21_transaction_download (1).csv"
        # self.csv_file_path = self.select_csv_file()
        self.csv_file_path = self.select_latest_csv()


    def select_csv_file(self):
        # Initialize tkinter and hide the main window
        root = Tk()
        root.withdraw()

        # Open the file dialog to select a CSV file
        file_path = filedialog.askopenfilename(
            title="Select transactions CSV File",
            filetypes=[("CSV Files", "*.csv")],
            initialdir="C:/Users/govil/Downloads/"
        )

        # Check if a file was selected
        if not file_path:
            messagebox.showerror("Error", "No file selected. Exiting program.")
            sys.exit()

        # Return the selected file path
        return file_path
    
    def select_latest_csv(self):
        downloads_folder = "C:/Users/govil/Downloads/"
        csv_files = glob.glob(os.path.join(downloads_folder, "*.csv"))

        if not csv_files:
            messagebox.showerror("Error", "No CSV files found in Downloads folder.")
            sys.exit()

        # Get the most recently modified CSV file
        latest_file = max(csv_files, key=os.path.getmtime)

        return latest_file
    
    def parse_csv_to_dataframe(self):

        # Check if the file is a CSV file, if not append '.csv'
        if not self.csv_file_path.endswith(".csv"):
            self.csv_file_path += '.csv'

        # get dataframe
        self.dataframe = pd.read_csv(filepath_or_buffer=self.csv_file_path)
        # print(self.dataframe.iloc[9:20])

        # Drop rows where the 'Description' column is "CAPITAL*" or "CREDIT-CASH BACK REWARD""
        self.dataframe = self.dataframe[~self.dataframe['Description'].str.startswith("CAPITAL")]
        self.dataframe = self.dataframe[~self.dataframe['Description'].str.startswith("CREDIT-CASH")]

        # Transfer non-null 'Credit' values to 'Debit' as negative
        self.dataframe['Debit'] = self.dataframe.apply(
            lambda row: -row['Credit'] if pd.notnull(row['Credit']) else row['Debit'], axis=1
        )
        # print(self.dataframe.iloc[9:20])

        # drop credit rows
        # self.dataframe = self.dataframe.dropna(subset=['Debit']) # don't need?

        # drop unecessary columns
        self.dataframe.drop(columns=["Card No.", "Posted Date", "Category", "Credit"], inplace=True)
        
        # replace date with day number
        self.dataframe["Sheet"] = self.dataframe["Transaction Date"].apply(lambda x: x[-5:-3] + "_" + x[-20:-6])
        self.dataframe["Transaction Date"] = self.dataframe["Transaction Date"].apply(lambda x: x[-2:])

        # Drop rows where 'Debit' column is greater than or equal to 1000
        self.dataframe = self.dataframe[self.dataframe['Debit'] < 1000]

        print(self.dataframe)

        # Convert DataFrame to a list of PersonalFinanceRow objects
        self.transactions_list = [
            PersonalFinanceRow(row["Transaction Date"], row["Description"], row["Debit"], row["Sheet"])
            for _, row in self.dataframe.iterrows()
        ]

        return None

    def add_items_to_sheet(self):
        # Define the scope and credentials for Google Sheets API
        SCOPES = ['https://www.googleapis.com/auth/spreadsheets']
        SERVICE_ACCOUNT_FILE = r"C:\Users\govil\OneDrive\Documents\Python projects\finance_tracker\keys_finance.json"

        # Load the credentials from the service account file
        creds = service_account.Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)
        
        # The ID of the Google Sheets spreadsheet
        spreadsheet_id = '1Bm-pQ_YUk__wVXQ-vyAzpcX04a5jSVRlUJFn2X3JHRM'
        service = build('sheets', 'v4', credentials=creds)
        sheets_list = list(set([transaction.sheet for transaction in self.transactions_list]))
        
        # Prepare lists for existing data
        google_sheets_list = []
        sheet_start_index = {}
        google_rows = {}

        for sheet_name in sheets_list:
            if sheet_name not in google_sheets_list:
                try:
                    sheet = service.spreadsheets()
                    result = sheet.values().get(spreadsheetId=spreadsheet_id, range=f'{sheet_name}!A2:E').execute()
                    row_list = result.get('values', [])
                    
                    google_sheets_list.append(sheet_name)
                    sheet_start_index[sheet_name] = len(row_list) + 2
                    google_rows[sheet_name] = row_list
                except Exception as e:
                    # If an exception occurs, print the error (optional) and set start point to 0 so not used
                    print(f"Error accessing {sheet_name}: {e}")
                    sheet_start_index[sheet_name] = 0
                    google_rows[sheet_name] = []


        # Initialize dictionary to collect new items by sheet
        new_items_by_sheet = {}
        
        # for transaction in self.transactions_list:
        #     print(transaction.sheet, transaction.to_list())

        # Check for new items to be added to the sheet
        for transaction in reversed(self.transactions_list):
            if transaction.sheet in google_sheets_list:
                found = False
                for row in google_rows[transaction.sheet]:
                    # Handle the formatting of the amount in the row
                    if row[3][3] == "(":
                        row[3] = "$  -" + row[3][4:]
                    if row[3][3:-1] == "-":
                        continue
                    elif int(row[0]) == transaction.date and row[1] == transaction.item_descrip and float(row[3][3:-1]) == transaction.amount:
                        found = True
                        break

                if not found:
                    if transaction.sheet not in new_items_by_sheet:
                        new_items_by_sheet[transaction.sheet] = []
                    new_items_by_sheet[transaction.sheet].append(transaction.to_list())

        # Add new items to the Google Sheets in batch
        for sheet_name, items in new_items_by_sheet.items():
            if sheet_start_index.get(sheet_name, 0) != 0:
                service.spreadsheets().values().update(
                    spreadsheetId=spreadsheet_id,
                    range=f'{sheet_name}!A{sheet_start_index[sheet_name]}',
                    valueInputOption='USER_ENTERED',
                    body={'values': items}
                ).execute()
                sheet_start_index[sheet_name] += len(items)
                print(f"{len(items)} items added to {sheet_name}.")

            # Print the item descriptions and the sheet they were added to
            for item in items:
                print(f"Added '{item[1]}'")
        # Print the number of items added
        print(f"Total items added: {sum(len(items) for items in new_items_by_sheet.values())}")


        return None

    def update_expense_data(self):
        # Update eBay data and add new parts to the Google Sheet
        self.parse_csv_to_dataframe()
        self.add_items_to_sheet()
        return None

# Create an instance of the ExpenseProcessor class and run the updater method
expense_processor = ExpenseProcessor()
expense_processor.update_expense_data()
input("Press Enter to exit...")
