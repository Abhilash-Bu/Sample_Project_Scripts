# Imports
import pandas as pd
import random
import os
import json

# Loading env variables
from dotenv import load_dotenv

load_dotenv()

# NLP
from spacy.matcher import PhraseMatcher
import en_core_web_sm

# CHATGPT
import openai


# Data processing location
def supporting_data_processing_location(
    city,
    state,
    sqlCity,
    sqlCitySearch,
    sqlStateName,
    sqlShortRegion,
    sqlZipcodeData,
) -> tuple:
    if city.lower() in sqlCitySearch.keys():
        city_val = True
    else:
        cityid = ""
        city_val = False
    # check whether city is state
    if city_val == False:
        if len(city) > 2:
            if city.lower() in sqlStateName.keys():
                state = city
                city = ""
            else:
                state = ""

        elif len(city) == 2:
            if city.lower() in sqlShortRegion.keys():
                state = city
                city = ""
            else:
                state = ""

        elif city == "":
            pass
    # get statedetails first:
    if len(state) == 2:
        if state.lower() in sqlShortRegion.keys():
            s_statename = sqlShortRegion[state.lower()][1]
            s_shortregion = state
            s_stateid = sqlShortRegion[state.lower()][0]
        else:
            s_statename = "N/A"
            s_shortregion = "N/A"
            s_stateid = 0
    elif len(state) > 2:
        if state.lower() in sqlStateName.keys():
            s_statename = state
            s_shortregion = sqlStateName[state.lower()][1]
            s_stateid = sqlStateName[state.lower()][0]
        else:
            s_statename = "N/A"
            s_shortregion = "N/A"
            s_stateid = 0
    else:
        s_statename = "N/A"
        s_shortregion = "N/A"
        s_stateid = 0

    # get locations with both city and state match
    if city != "":
        for each_city, city_val in sqlCity.items():
            if city.lower() == city_val[0].lower():
                cityid = each_city
                if (state != "") and (
                    state.upper() == city_val[1] or state.lower() == city_val[3]
                ):
                    # print('matched location----',city_val)
                    statename = city_val[3]
                    shortregion = city_val[1]
                    stateid = city_val[2]
                    is_remote = 0
                    break

                elif state == "":
                    statename = city_val[3]
                    shortregion = city_val[1]
                    stateid = city_val[2]
                    is_remote = 0
                    break
                else:
                    statename = s_statename
                    shortregion = s_shortregion
                    stateid = s_stateid
                    is_remote = 0
            else:
                cityid = 0
                statename = s_statename
                shortregion = s_shortregion
                stateid = s_stateid
                is_remote = 0

        if cityid == 0:
            for each_city, city_val in sqlCity.items():
                if city.lower() in city_val[0].lower():
                    cityid = each_city
                    if (state != "") and (
                        state.upper() == city_val[1] or state.lower() == city_val[3]
                    ):
                        # print('matched location----',city_val)
                        statename = city_val[3]
                        shortregion = city_val[1]
                        stateid = city_val[2]
                        is_remote = 0
                        break

                    elif state == "":
                        statename = city_val[3]
                        shortregion = city_val[1]
                        stateid = city_val[2]
                        is_remote = 0
                        break
                    else:
                        statename = s_statename
                        shortregion = s_shortregion
                        stateid = s_stateid
                        is_remote = 0
                else:
                    cityid = 0
                    statename = s_statename
                    shortregion = s_shortregion
                    stateid = s_stateid
                    is_remote = 0

    elif city == "" and state != "":
        city = "N/A"
        cityid = 0
        statename = s_statename
        shortregion = s_shortregion
        stateid = s_stateid
        is_remote = 0

    elif city == "" and state == "":
        cityid = 0
        city = "N/A"
        statename = "N/A"
        shortregion = "N/A"
        stateid = 0
        is_remote = 1

    else:
        cityid = 0
        statename = s_statename
        shortregion = s_shortregion
        stateid = s_stateid
        is_remote = 0

    zipcode_lst = []
    if city == "New York City":
        city = "New York"
    if (city != "N/A" or city != "") and statename != "N/A":
        for elements in sqlZipcodeData:
            if city.title() == elements[0] and statename.title() == elements[1]:
                zipcode_lst.append(elements)
        if len(zipcode_lst) == 0 and (
            (city == "" or city == "N/A") and statename != "N/A"
        ):
            for elements in sqlZipcodeData:
                if statename.title() == elements[1]:
                    zipcode_lst.append(elements)

        if len(zipcode_lst) > 0:
            randm_values = random.choices(zipcode_lst, k=1)[0]
            zipcode = randm_values[2]
            lat = str(randm_values[3])
            lng = str(randm_values[4])
            # print(randm_values)
        else:
            zipcode = "0"
            lat = "0"
            lng = "0"
    else:
        zipcode = "0"
        lat = "0"
        lng = "0"
    # print(
    #     "location----",
    #     city,
    #     cityid,
    #     statename,
    #     shortregion,
    #     stateid,
    #     zipcode,
    #     lat,
    #     lng,
    #     is_remote,
    # )
    return city, cityid, statename, shortregion, stateid, zipcode, lat, lng, is_remote


# Helper function to reading key skills from the file
def helper_read_key_skills(filepath: str) -> list:
    """Helper function which reads skills from the given file"""

    df_skills = pd.read_csv(filepath, header=None)
    df_skills = df_skills.drop_duplicates()
    skills = df_skills[0].tolist()

    # converting into lower case and returning a list
    return [skill.lower() for skill in skills]


# Data processing key skills
def supporting_data_processing_key_skills(text_data: str) -> list:
    """Parsing key skills from text data"""

    nlp = en_core_web_sm.load()
    matcher = PhraseMatcher(nlp.vocab)

    # Reading key skills from filepath
    skills_final = helper_read_key_skills(
        os.path.join(os.path.abspath("./"), "helper_tech_skills_new.txt")
    )
    stats_final = [nlp(text) for text in skills_final]

    matcher.add("skill_list_IT", None, *stats_final)

    # Declaring lists for proccessing
    keywords_IT = []
    tech_skills = []

    doc = nlp(text_data)
    matches = matcher(doc)

    for match_id, start, end in matches:
        rule_id = nlp.vocab.strings[match_id]
        span = doc[start:end]
        keywords_IT.append((rule_id, span.text))

    for skill_IT in keywords_IT:
        skill_IT = skill_IT[1]
        if skill_IT not in tech_skills:
            tech_skills.append(skill_IT)

    tech_skills = set(tech_skills)

    return tech_skills


# Data processing job description
def supporting_data_processing_chatgpt_job_text(jobtext: str,jobtitle:str) -> list:
    """Processing Job description by prompting chatgpt for job_role, skills, technologies and solr_search_string"""

    prompt = '''
   Context : "This is the job description, think step by step and fill fields as 'null' string if no exact data is found
   Step 1: Extract the exact sections of "job_role"
   Step 2: Extract the exact sections of "skills"
   Step 3: Extract the exact sections of "Technologies used"
   step 4: Generate a list of only 10 related job roles(not more than 10)for the jobtitle-'''+jobtitle+''' and make a string with 'OR' separated and send as solr_search_string.
   Step 5: Extract the exact sections of "solr_search_string"
   Step 5: Combine all the information generated from Steps 1-4 in the mentioned Example
   Step 6: Make sure that 'null' is a string and make neccessary changes
   Step 7: After filling out the information make sure that the data is a complete python dictionary"

   Example: "
   {
      "job_role":"" ,
      "skills":[] ,
      "technologies_used":[] ,
      "solr_searchstr":""       
   }
   "
   
   HTML Data: 
   "''' +jobtext+ '''
   "
   '''

    message = []
    message.append({"role": "user", "content": prompt})

    try:
        # SET GPT API KEY FROM THE ENVIRONMENT VAIRABLE
        openai.api_key = os.getenv("OPENAI_API_KEY_OTHER")

        # Prompting OpenAI
        openai_response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=message,
            temperature=0,
            top_p=1,
            frequency_penalty=0,
            presence_penalty=0,
        )

        # Tokens
        tokens_used = json.loads(str(openai_response["usage"]))
        # Response
        response_text = openai_response["choices"][0]["message"]["content"]

        try:
            # Text to Json
            response_text = json.loads(str(response_text))
        except Exception as e:
            response_text = ""
            print("[ERROR:] [SUPPORTING DATA PROCESSING] [OPENAI]", e)

    except Exception as e:
        response_text = ""
        print("[ERROR:] [SUPPORTING DATA PROCESSING] [OPENAI]", e)

    return response_text
