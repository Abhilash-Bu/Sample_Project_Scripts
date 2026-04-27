#!/usr/bin/env python
# coding: utf-8

# Selenium imports
from selenium import webdriver

# from seleniumwire import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options as options
from selenium.webdriver.remote.webelement import WebElement
from selenium.common import InvalidArgumentException
from selenium.common.exceptions import NoSuchElementException, NoSuchWindowException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

import requests

# Other file imports
from helper_check_is_unique import check_is_unique
from helper_main_local_insertion import main_local_insertion

from bs4 import BeautifulSoup
from datetime import date, datetime, timedelta
from dotenv import load_dotenv

import os
import time
import logging
import random
import csv
import pandas
import numpy as np
import pickle
import json
import re


# Custom Exception raising class
class NoRecordsToCreateJsonError(Exception):
    pass


class Webdriver:
    # Initialize Webdriver
    def __init__(self, driver):
        """Initializing Webdriver"""

        self.driver = driver

    # Sending keys slowly
    def slow_send_keys(
        self, element: WebElement, text: str, delay: float = 0.15
    ) -> None:
        """Send a text to an element one character at a time with a delay."""

        for character in text:
            element.send_keys(character)
            time.sleep(delay)

    # Navigate to job page
    def navigate_website_from_keyword(
        self,
        scrapping_website: str = "https://abacusgroupstaffing.com/jobs/?search_keywords=&search_location=&search_category=0",
        keyword: str = "Information Technology",
    ) -> None:
        """Navigate to the job pages for a particular job field"""

        self.driver.get(scrapping_website)
        time.sleep(2)

        keyword_button = self.driver.find_element(By.ID, "search_keywords")
        self.slow_send_keys(keyword_button, keyword)
        time.sleep(2)
        keyword_button.submit()

    # Scroll the page -> DOWN
    def scrolling_implementation_down(self) -> None:
        """Scrolls to the bottom of the page"""

        total_height = int(
            self.driver.execute_script("return document.body.scrollHeight")
        )
        for i in range(1, int(0.9 * total_height), 2):
            self.driver.execute_script("window.scrollTo(0, {});".format(i))
        time.sleep(2)

    # Scroll the page -> UP
    def scrolling_implementation_up(self) -> None:
        """Scrolls to the top of the page"""

        total_height = int(
            self.driver.execute_script("return document.body.scrollHeight")
        )
        for i in range(total_height, 1, -2):
            self.driver.execute_script("window.scrollTo(0, {});".format(i))
        time.sleep(2)

    # Check validity of value
    def check_if_element_is_valid(
        self, element: WebElement
    ) -> tuple[WebElement | str, bool]:
        """Check validity of element returns Element and boolean if element is valid or not"""

        if element:
            return element, True
        else:
            return "", False

    # Get all job information from a page
    def get_job_information(self, soup, href: str) -> tuple[list[str], list[str]]:
        """Extracts all the information from the job page and return keys, values"""

        # Company Name
        company_name = "Abacus Group's Client"

        # Job Title
        job_title = ""
        job_title_element = soup.find("strong", string="Job Title:")
        job_title_element, flag = self.check_if_element_is_valid(job_title_element)
        if flag:
            job_title = job_title_element.find_next_sibling("span").text
            # print("Job Title:", job_title)

        # Location
        location_element = soup.find("a", class_="google_map_link")
        location_element, flag = self.check_if_element_is_valid(location_element)
        if flag:
            location = location_element.text
            # print("Location:",location)

        # City and State
        city = location.split(",", 1)[0].strip()
        state = location.split(",", 1)[1].strip().split(" ")[0].strip()
        # print("City:",city)

        # Short Region
        short_region = ""

        # Job Type
        job_type = ""
        job_type_element = soup.find("span", class_="job-type")
        job_type_element, flag = self.check_if_element_is_valid(job_type_element)
        if flag:
            job_type = job_type_element.text.strip()
            # print("Job Type:", job_type)

        # Work Permit
        work_permit = ""

        # Job ID
        job_id = ""
        job_id_element = soup.find("strong", string="Job ID #")
        job_id_element, flag = self.check_if_element_is_valid(job_id_element)
        if flag:
            job_id = job_id_element.next_sibling.strip()
            # print("Job ID:", job_id)

        # Rate
        rate = ""
        rate_element = soup.find("strong", string="Rate:")
        rate_element, flag = self.check_if_element_is_valid(rate_element)
        if flag:
            rate = rate_element.find_next_sibling("span").text.strip().replace("\t", "")
            # print("Rate:", rate)

        # Salary
        salary = ""
        salary_element = soup.find("strong", string="Salary:")
        salary_element, flag = self.check_if_element_is_valid(salary_element)
        if flag:
            salary = (
                salary_element.find_next_sibling("span").text.strip().replace("\t", "")
            )
            # print("Salary:", salary)

        # Salary Range and Salary Type
        salary_range = ""  # If no salary is mentioned
        salary_type = ""
        if rate:  # Not empty
            salary_range = rate
            salary_type = "per hour"
        if salary:  # Not empty
            salary_range = salary
            salary_type = "per annum"

        # Experience
        experience = ""

        # Email
        email = ""

        # Skills
        skills = ""

        # Description
        description = ""
        description = str(soup.find("div", class_="job_description"))

        # Date Posted
        date_posted_element = soup.find("time")
        date_posted_element, flag = self.check_if_element_is_valid(date_posted_element)
        if flag:
            date_posted = date_posted_element.get("datetime")
            date_posted = datetime.strptime(date_posted, "%Y-%m-%d").strftime(
                "%d/%m/%Y"
            )

        # Company ID
        company_id = "61737"

        # Workplace
        workplace = ""
        workplace_element = soup.find("p", class_="job_tags")
        workplace_element, flag = self.check_if_element_is_valid(workplace_element)
        if flag:
            workplace = [a.text for a in workplace_element.find_all("a")]
            workplace = ", ".join(workplace)  # converting list into str
            # print('Workplace:', workplace)

        keys = [
            "companyname",
            "title",
            "location",
            "city",
            "state",
            "shortregion",
            "jobtype",
            "workpermit",
            "jobid",
            "salaryrange",
            "salarytype",
            "experience",
            "email",
            "skills",
            "jobdescription",
            "joblink",
            "date_posted",
            "companyid",
        ]

        values = [
            company_name,
            job_title,
            location,
            city,
            state,
            short_region,
            job_type,
            work_permit,
            job_id,
            salary_range,
            salary_type,
            experience,
            email,
            skills,
            description,
            href,
            date_posted,
            company_id,
        ]

        return keys, values

    # MAIN FUNCTION DRIVER--> EXTRACTION OF ALL JOBS (DEBUG HERE)
    def get_all_jobs_from_website(self, frequency: int, pages: int = 999) -> list[dict]:
        """MAIN FUNCTION DRIVER--> IMPLEMENTING ALL JOBS EXTRACTION FROM A WEBSITE and return a List of Dictionaries of Jobs"""

        # Print Statement
        text = "[IN PROGRESS:] [DATA EXTRACTION]"
        print(f"{text:.^80}")

        list_of_dictionaries = []
        for page_number in range(1, pages + 1):
            page_source_all_jobs = self.driver.page_source
            soup = BeautifulSoup(page_source_all_jobs, "html.parser")

            for li_tags in soup.find_all("li", class_="types_below"):
                for link in li_tags.find_all("a"):
                    href = link.get("href")
                    self.driver.get(href)

                    time.sleep(3)

                    page_source = self.driver.page_source
                    soup = BeautifulSoup(page_source, "html.parser")

                    keys, values = self.get_job_information(soup, href)
                    dictionary = dict(zip(keys, values))

                    # date_posted check required
                    is_unique = check_is_unique(
                        date_posted=dictionary["date_posted"],
                        frequency=frequency,  # Checking based on the frequency of extraction
                        company_id=dictionary["companyid"],
                        job_id=dictionary["jobid"],
                    )

                    # Appending only if Unique
                    if is_unique:
                        list_of_dictionaries.append(dictionary)
                    else:
                        # print(href, "Not within the date mentioned")
                        pass

                    self.driver.execute_script("window.history.go(-1)")
                    time.sleep(3)

            self.scrolling_implementation_down()

            try:
                next_link = self.driver.find_element(By.LINK_TEXT, "Next")
                next_link.click()
                time.sleep(2)
            except NoSuchElementException:
                break

        self.driver.close()

        # Print statement
        text = "[COMPLETED:] [DATA EXTRACTION]"
        print(f"{text:.^80}")

        return list_of_dictionaries


# Convert to .json
def convert_dict_to_json(
    list_of_dictionaries: list[dict],
    path: str = os.path.abspath("../../../data/json_files"),
) -> str:
    """Converts list of dictionaries into a .json file"""

    os.makedirs(path, exist_ok=True)

    datetime_format = datetime.now().strftime(
        "%m_%d_%Y_%H_%M"
    )  # month-date-year-hour-minute
    json_file_name = f"{datetime_format}_abacus_group.json"
    path = os.path.join(path, json_file_name)

    with open(path, "w") as jsonfile:
        json.dump(list_of_dictionaries, jsonfile)

    # Print statement
    text = "[COMPLETED:] [JSON FILE CREATED]"
    print(f"{text:.^80}")

    return path


# Convert to .csv
def convert_dict_to_csv(
    list_of_dictionaries: list[dict],
    path: str = os.path.abspath("../../../data/csv_files"),
) -> str:
    """Converts list of dictionaries into a .csv file"""

    os.makedirs(path, exist_ok=True)

    datetime_format = datetime.now().strftime(
        "%m_%d_%Y_%H_%M"
    )  # month-date-year-hour-minute
    csv_file_name = f"{datetime_format}_abacus_group.csv"
    path = os.path.join(path, csv_file_name)

    field_names = [
        "companyname",
        "title",
        "location",
        "city",
        "state",
        "shortregion",
        "jobtype",
        "workpermit",
        "jobid",
        "salaryrange",
        "salarytype",
        "experience",
        "email",
        "skills",
        "jobdescription",
        "joblink",
        "date_posted",
        "companyid",
    ]

    with open(path, "w", newline="") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=field_names)
        writer.writeheader()
        writer.writerows(list_of_dictionaries)

    # Print statement
    text = "[COMPLETED:] [CSV FILE CREATED]"
    print(f"{text:.^80}")

    return path


# Download proxy list
def download_proxy_list(
    proxy_url: str = "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=10000&country=us&ssl=all&anonymity=all",
) -> None:
    """Downloading new proxy list from website to store into the file"""

    file_name = "helper_proxy_urls.txt"
    r = requests.get(proxy_url)
    with open(file_name, "wb") as f:
        f.write(r.content)
    with open(file_name) as f:
        lines = f.read().splitlines()
    with open(file_name, "w") as f:
        for line in lines:
            print("http://" + line, file=f)

    return file_name


# Getting random proxy
def get_random_proxy(filename: str = "helper_proxy_urls.txt") -> object:
    """Getting random proxy from list of proxies from text file and returning options for selenium"""

    options_proxy = {"proxy": {"http": None}}

    with open("helper_proxy_urls.txt", "r") as file:
        lines = file.readlines()
        proxies = [line.strip() for line in lines if line.strip()]

    # Randomly pick one proxy
    random_proxy = random.choice(proxies)

    # Set the chosen proxy as the value for "http" key
    options_proxy["proxy"]["http"] = random_proxy

    # print(options_proxy)
    return options_proxy


if __name__ == "__main__":
    # Webdriver options
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--headless=new")
    options.add_argument("--log-level=3")

    # Downloads new proxy list everytime
    # file_name = download_proxy_list()

    file_name = "helper_proxy_urls.txt"

    # Gets random proxy from the proxy list
    options_proxy = get_random_proxy(file_name)

    # Print statement
    text = f"[PROXY:] [{options_proxy}]"
    print(f"{text:.^80}")

    # driver = webdriver.Chrome(options=options, seleniumwire_options=options_proxy)
    driver = webdriver.Chrome(options=options)
    chrome = Webdriver(driver=driver)
    chrome.navigate_website_from_keyword(
        keyword="Information Technology"
    )  # Specify the KEYWORD HERE FOR JOB
    time.sleep(3)

    list_of_dictionaries = chrome.get_all_jobs_from_website(frequency=1)
    # print(list_of_dictionaries)

    # Raising Error if list_of_dictionaries are null
    try:
        if len(list_of_dictionaries) != 0:
            path = convert_dict_to_json(list_of_dictionaries=list_of_dictionaries)
            # Local Insertion and data processing happening here
            main_local_insertion(path)

        else:
            raise NoRecordsToCreateJsonError("No records to create json")
    except Exception as e:
        raise
