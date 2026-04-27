# Webscraping Imports
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options as options
from selenium.webdriver.remote.webelement import WebElement
from selenium.common import InvalidArgumentException
from selenium.common.exceptions import NoSuchElementException, NoSuchWindowException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

import requests
from bs4 import BeautifulSoup

# OpenAI Import
import openai

# .env load
from dotenv import load_dotenv

# Imports
import sys
import os
import json
import time
import logging
import pandas as pd
import numpy as np
from datetime import datetime

# File Imports
from helper_establish_connections import establish_connections


# Custom Exception Handling
class LinkedInProfileAccessException(Exception):
    def __init__(self, message="[ERROR:] [UNABLE TO ACCESS LINKEDIN PROFILE]"):
        super().__init__(message)


class Webdriver:
    # Initialize Webdriver
    def __init__(self, driver):
        """Initializing Webdriver"""

        self.driver = driver

    # Configure of secrets
    def configure_secrets(self) -> None:
        """Load Secrets/API keys from OS Environment"""

        load_dotenv(
            r"C:\Users\local-user\Desktop\D3EStudios\src\recruiter_application\.env"
        )

    # Sending keys slowly
    def slow_send_keys(
        self, element: WebElement, text: str, delay: float = 0.15
    ) -> None:
        """Send a text to an element one character at a time with a delay."""

        for character in text:
            element.send_keys(character)
            time.sleep(delay)

    # Log-in to linkedin account
    def profile_login(
        self,
        user: str,
        pas: str,
        scrapping_website: str = "https://www.linkedin.com/login?fromSignIn=true&trk=guest_homepage-basic_nav-header-signin",
    ) -> None:
        """Log-in to LinkedIn when provided with username and password"""

        self.driver.get(scrapping_website)
        time.sleep(2)

        username = self.driver.find_element(By.ID, "username")
        self.slow_send_keys(username, user)
        time.sleep(2)

        password = self.driver.find_element(By.ID, "password")
        self.slow_send_keys(password, pas)
        time.sleep(2)

        log_in_button = self.driver.find_element(By.XPATH, '//*[@type="submit"]')
        log_in_button.click()

    # Log-in to linkedin account by pausing until sign-in is done by user
    def profile_login_pause_signin_until_completed_by_user(
        self,
        scrapping_website: str = "https://www.linkedin.com/login?fromSignIn=true&trk=guest_homepage-basic_nav-header-signin",
    ) -> None:
        """Pauses scraper until sig-in page is navigated by user"""

        self.driver.get(scrapping_website)
        time.sleep(2)

        while True:
            try:
                self.driver.find_element(
                    By.XPATH, '//*[@type="submit"]'
                )  # Checking by ID if any verification page is opened
                time.sleep(5)
                # Alert message goes here
            except NoSuchElementException:
                break

    # Bypass security of LinkedIn --> Alert message implementation goes here
    def pause_profile_verification_until_bypassed_by_human(self) -> None:
        """Pauses scraper until verification is bypassed by human intervention"""

        while True:
            try:
                self.driver.find_element(
                    By.ID, "app__container"
                )  # Checking by ID if any verification page is opened
                time.sleep(5)
                # Alert message goes here
            except NoSuchElementException:
                break

    # Get Linkedin urls from roles list
    def get_linkedin_urls_based_on_roles(
        self, each_role, linkedin_urls_in_db: list, no_of_urls_desired: int = 25
    ):  # Number of desired urls for specific role (Model accuracy is ~60%)
        """Get Linkedin Urls based on list of roles provided"""

        # Print Statement
        text = "[IN PROGRESS:] [LINKEDIN URL EXTRACTION]"
        print(f"{text:.^80}")

        linkedin_urls = []

        role = each_role.lower().replace("_", "%20")

        # Setting up the number of page numbers
        page_no = 1
        no_of_urls_in_db = 0

        # Get number of URLs by checking in Linkedin DB
        while True:  # True until we reach a desired number of URLs
            # Url to get the role page
            url = f"https://www.linkedin.com/search/results/people/?geoUrn=%5B%22103644278%22%5D&keywords=%22{role}%22&origin=FACETED_SEARCH&page={page_no}"

            self.driver.get(url)  # login page
            time.sleep(3)
            soup = BeautifulSoup(self.driver.page_source, "html.parser")
            url_elements = soup.find_all(
                "span", class_="entity-result__title-text t-16"
            )
            if len(url_elements) > 0:
                for span_tag in url_elements:
                    for link in span_tag.find_all("a"):
                        # print(link)
                        matchlink = (
                            link["href"].split("?")[0].replace("https://www.", "")
                        )
                        # print(matchlink)

                        if "search" not in matchlink and "headless" not in matchlink:
                            if matchlink not in linkedin_urls_in_db.keys():
                                linkedin_urls.append([link["href"], each_role])
                                no_of_urls_in_db += 1

                        # Breaking all the loops if the desired number of URLS are extracted
                        if no_of_urls_in_db >= no_of_urls_desired:
                            break
                    if no_of_urls_in_db >= no_of_urls_desired:
                        break
                if no_of_urls_in_db >= no_of_urls_desired:
                    break
                page_no += 1
            else:
                break

        # Print Statement
        text = f"[COMPLETED:] [ROLE:] [{each_role}] [NO:] [{no_of_urls_in_db}]"
        print(f"{text:.^40}")

        # Print Statement
        text = f"[COMPLETED:] [ALL ROLES:] [NO:] [{len(linkedin_urls)}]"
        print(f"{text:.^80}")

        return linkedin_urls

    # Getting profile data from linkedin
    def help_get_linkedin_profile_data(self) -> list:
        """Helper function to get HTML data from LinkedIn profile page"""

        linkedin_profile_data = []
        try:
            soup = BeautifulSoup(self.driver.page_source, "html.parser")
            for extracted_data in soup.find_all("span"):
                linkedin_profile_data.append(extracted_data.get_text())

        except Exception as e:
            print("[ERROR:] [LINKEDIN PROFILE DATA]", e)

        finally:
            return linkedin_profile_data

    # Getting contact info data from linkedin
    def help_get_linkedin_contact_data(self) -> list:
        """Helper function to get HTML data from LinkedIn contact page"""

        linkedin_contact_data = []
        try:
            # Clicking the contact info
            contact_info = self.driver.find_element(By.LINK_TEXT, "Contact info")
            contact_info.click()
            time.sleep(3)

            soup = BeautifulSoup(self.driver.page_source, "html.parser")
            for extracted_data in soup.findAll(
                "div", attrs={"class": "artdeco-modal__content"}
            ):
                linkedin_contact_data.append(extracted_data.get_text())

        except Exception as e:
            print("[ERROR:] [LINKEDIN CONTACT DATA]")

        finally:
            return linkedin_contact_data

    # Getting entire profile data from linkedin
    def get_linkedin_entire_data(self, linkedin_url: str) -> str:
        """Combines and formats LinkedIn Profile and Contact data"""

        try:
            self.driver.get(linkedin_url)
            time.sleep(5)
            linkedin_profile_data = self.help_get_linkedin_profile_data()
            time.sleep(3)
            linkedin_contact_data = self.help_get_linkedin_contact_data()
            time.sleep(3)

            if not linkedin_contact_data:
                raise LinkedInProfileAccessException()

            # Preprocessing the data
            linkedin_data = (
                linkedin_profile_data + linkedin_contact_data
            )  # Joining data from both extractors
            linkedin_data = [
                store.strip() for store in linkedin_data
            ]  # Removing \n values
            linkedin_data = " ".join(linkedin_data)  # Forming text data

            return linkedin_data

        except LinkedInProfileAccessException as e:
            print(e)

        except Exception as e:
            print("[ERROR:] [LINKEDIN ENTIRE DATA]", e)

    # closing the driver
    def close_driver(self):
        """Closes the current driver window"""

        self.driver.close()

    # closing all the drivers
    def quit_driver(self):
        """Closes all open driver windows"""
        self.driver.quit()


# Get linkedin urls from database
def get_linkedin_urls_from_database() -> list:
    """Get already exisiting LinkedIn Urls from database"""

    # Prod connection establish
    mysql_connection, _ = establish_connections()
    cursor = mysql_connection.cursor()

    sql_query = "SELECT linkedin_url,id FROM jobsnprofiles_2022.jnp_linkedin_profiles;"

    cursor.execute(sql_query)
    role_data = cursor.fetchall()

    linkedin_urls = {element[0]: element[1] for element in role_data}

    return linkedin_urls


# Get data from ChatGPT API
def get_chatgpt_data(
    prompt_data: str, model: str, iterations: int, user: int
) -> tuple[dict | str, bool]:
    """Requests ChatGPT API to summarize data in JSON Format"""

    openai.api_key = os.getenv("OPENAI_API_KEY")
    chatgpt_success = False
    for _ in range(1, iterations + 1):
        response = openai.ChatCompletion.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a LinkedIn information parser, based on provided HTML data about individual person extract required information and output as a dictionary.",
                },
                {"role": "user", "content": prompt_data},
            ],
        )
        chatgpt_data = response.choices[0].message["content"]

        # Print Statement
        text = f"[IN PROGRESS:] [TRY:] [{_}]"
        print(text)

        try:
            # Checking if the data given has proper JSON format
            chatgpt_data = json.loads(chatgpt_data)
            # Checking if the data give has proper field values in Location and Experience (Only then useful to get_apollo_data)
            if (
                chatgpt_data["name"]
                and chatgpt_data["location"]
                and chatgpt_data["experience"][0]["company"]
            ):
                chatgpt_success = True
                # print("[SUCCESS]")
                return chatgpt_data, chatgpt_success  # return dict, bool
        except:
            # print("[FAILED]")
            pass

    return chatgpt_data, chatgpt_success  # return str, bool


# Prompt Engineering information added
def get_prompt_data(entire_linkedin_text):
    """Prompt Engineering Formatting is mentioned here"""

    # Context : "Extract the exact sections of 'Name', 'Professional Headline', 'About', 'Location', 'Contact Information', 'Experience', 'Projects', 'Skills' and output in a completed mentioned JSON Format Example. Leave blank fields if no exact data is found"
    input_text = (
        '''
    Context : "Think step by step and fill fields as 'null' string if no exact data is found
    Step 1: Extract the exact sections of 'Name'
    Step 2: Extract the exact sections of 'Professional Headline' if null take from first experience title
    Step 3: Extract the exact sections of 'About'
    Step 4: Extract the exact sections of 'Location'
    Step 5: Extract the exact sections of 'experience_in_years'
    Step 6: Extract the exact sections of 'Contact Information' as a python list
    Step 7: Extract the exact sections of 'Experience'
    Step 8: Extract the exact sections of 'Skills'
    Step 9: Combine all the information generated from Steps 1-8 in the mentioned Example
    Step 10: Make sure that 'null' is a string and make neccessary changes
    Step 11: After filling out the information make sure that the data is a complete python dictionary"

    Example: "
    {
        "name": ,
        "professional_headline": ,
        "about": ,
        "location": ,
        "experience_in_years": ,
        "contact_information": {
        "linkedin": ,
        "github": ,
        "phone": [],
        "email": []
        },
        "experience": [
            {
                "title": ,
                "company": ,
                "location": ,
                "duration": ,
                "startdate": ,
                "enddate": ,
                "description":
            }
        ],
        "skills": [
        ]
    }
    "

    HTML Data: 
    "'''
        + entire_linkedin_text
        + """
    "
    """
    )

    return input_text


# Get data from Apollo API
def get_apollo_data(
    name: str, location: str, organization_name: str, linkedin_url: str
) -> dict:
    """Requests Apollo API to extract data of the person"""

    url = "https://api.apollo.io/v1/people/match"
    data = {
        "api_key": os.getenv("APOLLO_API_KEY"),
        "name": name,
        "city": location,
        "organization_name": organization_name,
        "linkedin_url": linkedin_url,
        "reveal_personal_emails": True,
    }
    headers = {"Cache-Control": "no-cache", "Content-Type": "application/json"}
    response = requests.request("POST", url, headers=headers, json=data)
    apollo_data = json.loads(response.text)

    # Printing data
    print("[APOLLO] [DATA]....", end="")
    print(apollo_data)

    return apollo_data


# Enrich data
def enrich_chatgpt_data_with_apollo_data(chatgpt_data: dict) -> dict:
    """Enrich ChatGPT data with Apollo data"""

    name = chatgpt_data["name"]
    city = chatgpt_data["location"]
    organization_name = chatgpt_data["experience"][0]["company"]
    linkedin_url = chatgpt_data["contact_information"]["linkedin"]

    apollo_data = get_apollo_data(
        name=name,
        location=city,
        organization_name=organization_name,
        linkedin_url=linkedin_url,
    )

    # Enriching chatgpt data with apollo data (Name, Email, Phone)

    # 1-->Name Enrichment
    chatgpt_data["name"] = apollo_data["person"]["name"]

    # 2-->Email Enrichment
    if apollo_data["person"]["email"] is not None:
        chatgpt_data["contact_information"]["email"].append(
            apollo_data["person"]["email"]
        )

    # 3-->Phone Enrichment
    try:  # trying method 1
        sanitized_number = [
            entry["sanitized_number"]
            for entry in apollo_data["person"]["contact"]["phone_numbers"]
        ]
    except:
        try:  # trying method 2
            sanitized_number = [
                entry["sanitized_number"]
                for entry in apollo_data["person"]["phone_numbers"]
            ]
        except:
            sanitized_number = []
    finally:
        chatgpt_data["contact_information"]["phone"] = [
            *chatgpt_data["contact_information"]["phone"],
            *sanitized_number,
        ]  # unwrapping numbers
        return chatgpt_data


# Configure Webdriver options
def configure_webdriver_options() -> options:
    """Configures Webdriver options"""

    options = webdriver.ChromeOptions()
    options.add_argument("--incognito")
    options.add_argument("--start-maximized")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    return options


# Main function
def main(role):
    # Getting Linkedin urls from database
    linkedin_urls_in_db = get_linkedin_urls_from_database()

    # Chrome Driver
    driver = webdriver.Chrome(options=configure_webdriver_options())
    chrome = Webdriver(driver=driver)

    # Configure secrets and logging in
    chrome.configure_secrets()

    chrome.profile_login_pause_signin_until_completed_by_user()
    # chrome.profile_login(user, pas)
    time.sleep(3)

    # Bypass verification if any
    chrome.pause_profile_verification_until_bypassed_by_human()
    time.sleep(3)

    # Get Linkedin urls based on roles
    linkedin_urls = chrome.get_linkedin_urls_based_on_roles(
        each_role=role, linkedin_urls_in_db=linkedin_urls_in_db, no_of_urls_desired=30
    )

    # Creating a Dataframe
    df = pd.DataFrame(linkedin_urls, columns=["urls", "search_role"])

    # Creating path for Dataframe
    path: str = os.path.abspath("../../data/csv_files")
    os.makedirs(path, exist_ok=True)
    datetime_format = datetime.now().strftime(
        "%m_%d_%Y_%H_%M"
    )  # month-date-year-hour-minute
    csv_file_name = f"linkedin_urls_{datetime_format}.csv"
    csv_file_path = os.path.join(path, csv_file_name)

    # Writing to CSV
    df.to_csv(csv_file_path, index=False)

    time.sleep(3)

    # Reading from CSV
    linkedin_urls = pd.read_csv(csv_file_path)["urls"].values.tolist()
    search_role = pd.read_csv(csv_file_path)["search_role"].values.tolist()

    # Looping over Linkedin Urls
    for user, linkedin_url in enumerate(linkedin_urls):
        # Time Delay between each URL
        time.sleep(10)
        try:
            chatgpt_unsuccessful_linkedin_urls = []
            chatgpt_unsuccessful_data = []
            enrichment_unsuccessful_linkedin_urls = []
            enrichment_unsuccessful_data = []

            time.sleep(3)

            # Setting logging
            # name_format = datetime.now().strftime("%m_%d_%Y_%H_%M_%S")
            # log_file_name = f"{name_format}.log"
            # log_folder_path = os.path.join(
            #     r"D:\linkedin_git\linkedin_scraping", "logs"
            # )
            # os.makedirs(log_folder_path, exist_ok=True)
            # log_file_path: str = os.path.join(
            #     r"D:\linkedin_git\linkedin_scraping", "logs", log_file_name
            # )
            # formatter1 = "%(levelname)s LOGGING %(name)s --> %(message)s"
            # logging.basicConfig(
            #     level=logging.INFO,
            #     filename=log_file_path,
            #     filemode="w",
            #     format=formatter1,
            # )
            # logger1 = logging.getLogger("OUTPUT")

            # Print Statement
            text = f"[USER:] [{user + 1}]"
            print(f"{text:.^80}")

            linkedin_data = chrome.get_linkedin_entire_data(linkedin_url=linkedin_url)
            prompt_data = get_prompt_data(linkedin_data)
            chatgpt_data, chatgpt_success = get_chatgpt_data(
                prompt_data=prompt_data,
                model="gpt-3.5-turbo-16k",
                iterations=2,
                user=user,
            )

            if chatgpt_success:
                print("[CHATGPT] [DATA]....", end="")
                print(chatgpt_data)

                # Enrichment of ChatGPT is only ~60% accurate
                enriched_chatgpt_data = enrich_chatgpt_data_with_apollo_data(
                    chatgpt_data=chatgpt_data
                )

                # Appending role to enriched_chatgpt_data
                enriched_chatgpt_data["search_role"] = search_role[user]

                # if (
                #     enriched_chatgpt_data["contact_information"]["phone"]
                #     or enriched_chatgpt_data["contact_information"]["email"]
                # ):

                # logger1.info(enriched_chatgpt_data)

                print("[ENRICHMENT] [DATA]....", end="")
                print(enriched_chatgpt_data)

                json_file_name = f"linkedin_profiles_{datetime.now().date()}.json"
                json_file_path = os.path.join(
                    r"C:\Users\abhil\Documents\D3EStudios\data\json_files",
                    json_file_name,
                )
                with open(json_file_path, "a") as log_file:
                    json.dump(enriched_chatgpt_data, log_file)
                    # print(enriched_chatgpt_data)

                # else:  # enrichment unsuccessful --> Apollo.io unable to get either "phone" or "email" for the profile
                #     enrichment_unsuccessful_linkedin_urls.append(linkedin_url)
                #     enrichment_unsuccessful_data.append(chatgpt_data)
            else:  # chatgpt unsuccessful --> if response from chatgpt is incorrect
                chatgpt_unsuccessful_linkedin_urls.append(linkedin_url)
                chatgpt_unsuccessful_data.append(chatgpt_data)

        # No Window Exception
        except NoSuchWindowException:
            raise

        # Printing all other Exception
        # except Exception as e:
        #     print("exception---", e)

    if enrichment_unsuccessful_linkedin_urls:
        print("Enrichment Unsuccessful List")
        print(enrichment_unsuccessful_linkedin_urls)
        print(enrichment_unsuccessful_data)

    if chatgpt_unsuccessful_linkedin_urls:
        print("ChatGPT Unsuccessful List")
        print(chatgpt_unsuccessful_linkedin_urls)
        print(chatgpt_unsuccessful_data)


if __name__ == "__main__":
    # Check if the correct number of arguments is provided
    if len(sys.argv) != 2:
        print("Usage: python recruiter_application.py arg1")
        sys.exit(1)

    # Retrieve the command line arguments
    argument = sys.argv[1]
    words = argument.split("/")

    role = words[1]

    # print(role)

    main(role="Information Technology")
