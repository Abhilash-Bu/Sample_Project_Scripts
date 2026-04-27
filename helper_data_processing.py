# Import
import re
import pandas as pd
from bs4 import BeautifulSoup


# File Imports
from helper_get_mysql_data import get_my_sql_data

from helper_data_processing_supporting import supporting_data_processing_location
from helper_data_processing_supporting import supporting_data_processing_key_skills
from helper_data_processing_supporting import (
    supporting_data_processing_chatgpt_job_text,
)


# Exception class
class NoRecordsToInsertError(Exception):
    pass


# Creating empty df with column names to insert processed data
def create_empty_dataframe() -> pd.DataFrame:
    """Creating new empty dataframe with column names"""

    # Creating pandas data frame with column names
    column_names = [
        "uid",
        "companyid",
        "title",
        "alias",
        "jobtype",
        "jobtypeid",
        "salaryrangefrom",
        "salaryrangetxt",
        "salaryrangetype",
        "description",
        "qualifications",
        "preferredskills",
        "preferredskillsName",
        "ai_skills",
        "technologies_used",
        "statename",
        "stateid",
        "shortregion",
        "city",
        "cityid",
        "contactname",
        "contactemail",
        "created",
        "workpermitname",
        "requiredtravel",
        "zipcode",
        "companyName",
        "jobid",
        "joblink",
        "jobapplylink",
        "jobcategory",
        "lng",
        "lat",
        "logo_url",
        "solr_search_str",
        "is_remote",
        "workpermitid",
    ]

    return pd.DataFrame(columns=column_names)


# Convert Json to Unprocessed df jobs
def convert_json_to_dataframe(json_path: str) -> pd.DataFrame:
    """Convert Json into Dataframe"""

    try:
        # To raise FileNotFoundError
        with open(json_path):
            pass
        # Drop duplicates
        unprocessed_df_jobs = pd.read_json(json_path).drop_duplicates(
            subset=["title", "jobtype", "jobid"]
        )
        # Replacing NaN or NA values with ""
        unprocessed_df_jobs = unprocessed_df_jobs.fillna("")
        return unprocessed_df_jobs

    except FileNotFoundError as e:
        raise


# Convert Unprocessed df jobs into Processed df jobs
def data_processing(unprocessed_df_jobs: pd.DataFrame) -> pd.DataFrame:
    """Processes data and append to empty dataframe"""

    # Printing message
    text = "[IN PROGRESS:] [DATA PROCESSING]"
    print(f"{text:.^80}")

    # Retrive data from MySQL
    (
        sqlCity,
        sqlCitySearch,
        sqlShortRegion,
        sqlStateName,
        sqlCountryId,
        sqlCompany,
        sqlSalaryRangeType,
        sqlJobSkills,
        sqlJobType,
        sqlWorkPermit,
        sqlZipcodeData,
        sqlZipcodeMatch,  # If Website already have ZipCode
        _,
    ) = get_my_sql_data()

    # Create empty dataframe
    processed_df_jobs = create_empty_dataframe()

    # Iterating each row of dataframe
    for index, each_job in unprocessed_df_jobs.iterrows():
        try:
            # Creating blank variables
            (
                uid,
                country_id,
                companyid,
                title,
                alias,
                jobtype,
                jobtypeid,
                duration,
                salaryrangetxt,
                description,
                qualifications,
                preferredskills,
                preferredskillsName,
                statename,
                stateid,
                shortregion,
                city,
                cityid,
                contactname,
                contactemail,
                created,
                workpermitname,
                requiredtravel,
                salaryrangefrom,
                zipcode,
                companyName,
                jobid,
                jobapplylink,
                jobcategory,
                lng,
                lat,
                logo_url,
                solr_search_str,
                ai_skills,
                technologies_used,
                workpermitid,
            ) = [""] * 36

            # Data Processing Beginning

            requiredtravel = 0

            # Row beginning print message
            text = "[IN PROGRESS:] [DATA PROCESSING ROW]: "
            text += f"{index+1}"
            print(f"{text:.^72}")

            # title
            title = each_job["title"].strip()

            # contactemail
            if each_job["email"]:
                contactemail = each_job["email"]

            # city, cityid, statename, shortregion, stateid, zipcode, lat, lng, is_remote
            try:
                location = each_job["location"]
                city = each_job["city"].strip()
                if city == "New York":
                    city = "New York City"
                is_remote = 0
                if each_job["state"] == "" and each_job["shortregion"] != "":
                    state = each_job["shortregion"].strip()
                elif each_job["state"] != "" and each_job["shortregion"] == "":
                    state = each_job["state"].strip()
                else:
                    city = ""
                    state = ""
                    is_remote = 1
                (
                    city,
                    cityid,
                    statename,
                    shortregion,
                    stateid,
                    zipcode,
                    lat,
                    lng,
                    is_remote,
                ) = supporting_data_processing_location(
                    city,
                    state,
                    sqlCity,
                    sqlCitySearch,
                    sqlStateName,
                    sqlShortRegion,
                    sqlZipcodeData,
                )
            except Exception as e:
                print(
                    "[ERROR:] [DATA PROCESSING] [city, cityid, statename, shortregion, stateid, zipcode, lat, lng, is_remote]",
                    e,
                )

            # jobtype and jobtypeid
            try:
                contract_types = [
                    "contract-to-hire",
                    "contract",
                    "temp to perm",
                    "temp",
                    "contracttohire",
                    "temporary",
                    "contract to hire",
                ]
                full_time_types = [
                    "direct-hire",
                    "perm",
                    "direct hire",
                    "permanent",
                ]
                jobtype = each_job["jobtype"]
                if jobtype.lower() in contract_types:
                    jobtypeid = "10"
                    jobtype = "Contract Based"
                elif jobtype.lower() in full_time_types:
                    jobtypeid = "1"
                    jobtype = "Full-Time"

                if jobtype == "":
                    jobtypeid = "10"
                    jobtype = "Contract Based"
                else:
                    if jobtype.lower() in sqlJobType.keys():
                        jobtypeid = sqlJobType[jobtype.lower()]
                    else:
                        jobtypeid = "10"
                        jobtype = "Contract Based"
            except Exception as e:
                print("[ERROR:] [DATA PROCESSING] [jobtype, jobtypeid]", e)

            # workpermit
            try:
                workpermit = each_job["workpermit"]
                if workpermit == "":
                    workpermitname = "GC,USC,H1,EAD"
                    workpermitid = "1,2,3,7"
                else:
                    for each_wrkpermt in sqlWorkPermit:
                        if each_wrkpermt in workpermit:
                            workpermitname = workpermitname + "," + each_wrkpermt
                            workpermitname = workpermitname.lstrip(",")
                            workpermitid = (
                                workpermitid + "," + sqlWorkPermit[each_wrkpermt]
                            )
                            workpermitid = workpermitid.lstrip(",")
            except Exception as e:
                print("[ERROR:] [DATA PROCESSING] [WORK_PERMIT]", e)

            # jobid
            jobid = each_job["jobid"]

            # salaryrangefrom, salaryrangetxt, salaryrangetype
            try:
                salaryrangefrom = each_job["salaryrange"]
                if salaryrangefrom != "":
                    salaryrangetxt = each_job["salarytype"]
                    if salaryrangetxt == "Hourly":
                        salaryrangetxt = "Per Hour"
                    elif salaryrangetxt == "Yearly" or salaryrangetxt == "per annum":
                        salaryrangetxt = "Per Year"
                    elif salaryrangetxt == "Monthly":
                        salaryrangetxt = "Per Month"

                    if salaryrangetxt.lower() in sqlSalaryRangeType:
                        salaryrangetype = sqlSalaryRangeType[salaryrangetxt.lower()]
                    else:
                        salaryrangetype = 0
                else:
                    salaryrangefrom = 0
                    salaryrangetxt = "N/A"
                    salaryrangetype = 0
            except Exception as e:
                print(
                    "[ERROR:] [DATA PROCESSING] [salaryrangefrom, salaryrangetxt, salaryrangetype]",
                    e,
                )

            # skills
            try:
                skills = each_job["skills"]
            except Exception as e:
                print("[ERROR:] [DATA_PROCESSING] [skills]", e)

            # description
            try:
                # Job Description extraction
                jobdesc_str = BeautifulSoup(
                    "<div>" + each_job["jobdescription"] + "</div>", "html.parser"
                )

                # Creating a skills_text which is used in preferredskills and openai_skills
                skills_text = "jobtitle - {} ".format(
                    title
                ) + jobdesc_str.text.strip().replace("\xa0", "")

                # Removing all attributes in tag
                for tag in jobdesc_str.find_all():
                    for val in list(tag.attrs):
                        del tag.attrs[val]

                # Replacing attributes
                jobdesc_str = str(jobdesc_str).replace("'", "'").replace("\n ", "")

                # Checking if <div> tag
                if jobdesc_str[:5] == "<div>":
                    # print("yes")
                    description = (
                        re.sub(
                            "<div>",
                            '<div style="font-family: Roboto, sans-serif; font-size: 16px; line-height: 30px;">',
                            str(jobdesc_str),
                            count=1,
                        )
                        .replace("\n", "")
                        .replace("\xa0", "")
                    )

                # Checking if <p> tag
                if "<p>" in jobdesc_str:
                    description = re.sub(
                        "<p>",
                        '<p style="font-family: Roboto, sans-serif; font-size: 16px; line-height: 30px;">',
                        str(description),
                    ).replace("\n", "")
                else:
                    # print("no <p> tag")
                    pass

                # Checking if <h4> tag
                if "<h4>" in jobdesc_str:
                    description = re.sub(
                        "<h4>Job Description</h4>", "", str(description)
                    )
                    description = re.sub(
                        "<h4>",
                        '<h4 style="font-family: Roboto, sans-serif; font-size: 18px; font-weight: 700;">',
                        str(description),
                    )
                else:
                    # print("no <h4> tag")
                    pass

                # Checking if <li> tag
                if "<li>" in jobdesc_str:
                    description = re.sub(
                        "<li>",
                        '<li style="font-family: Roboto, sans-serif; font-size: 16px; line-height: 30px;">',
                        str(description),
                    )
                else:
                    # print("no <li> tag")
                    pass

                # Checking if <span> tag
                if "<span>" in jobdesc_str:
                    description = re.sub(
                        "<span>",
                        '<span style="font-family: Roboto, sans-serif; font-size: 16px;">',
                        str(description),
                    )
                else:
                    # print("no <span> tag")
                    pass

                # Checking if <br> tag
                # if '<br/><br/>' in jobdesc_str:
                #     description = re.sub('<br/><br/>', '<br/>', str(description))
                # if '<br><br>' in jobdesc_str:
                #     description = re.sub('<br><br>', '<br>', str(description))

            except Exception as e:
                print("[ERROR:] [DATA PROCESSING] [description]", e)

            # experience
            experience = each_job["experience"]
            if experience == "":
                experience = 0

            # email
            email = each_job["email"]

            # joblink
            joblink = each_job["joblink"]

            # dateposted = each_job['date_posted']

            # companyid
            companyid = int(each_job["companyid"])

            # alias
            alias = title.lower()

            # qualifications
            qualifications = "Bachelor's Of Degree"

            # jobcategory
            jobcategory = 13

            # uid and logo_url
            if companyid in sqlCompany:
                uid = sqlCompany[companyid][0]
                if uid is None:
                    uid = ""
                companyName = sqlCompany[companyid][1]
                logo_url = sqlCompany[companyid][2]
                if logo_url == "" or logo_url == None:
                    logo_url = sqlCompany[companyid][3]
                    if logo_url == None:
                        logo_url = ""

            # jobapplylink
            if joblink:
                jobapplylink = 1
            else:
                jobapplylink = 0

            # preferredskills
            # Getting text_skills from function calling
            tech_skills = supporting_data_processing_key_skills(skills_text.lower())
            # Combining all the skills
            if skills:
                skills = tech_skills + skills

            if len(skills) != 0:
                for skill in skills:
                    try:
                        if skill in sqlJobSkills.keys():
                            preferredskills = (
                                preferredskills + ", " + str(sqlJobSkills[skill])
                            )
                            preferredskills = preferredskills.replace(" ", "").lstrip(
                                ","
                            )
                            preferredskillsName = preferredskillsName + ", " + skill
                            preferredskillsName = preferredskillsName.lstrip(
                                ", "
                            ).title()
                    except Exception as e:
                        print("[ERROR:] [DATA PROCESSING] [preferredskills]", e)

            # ai_skills and solr_search_str
            openai_skills = supporting_data_processing_chatgpt_job_text(
                re.sub(r"\s+", " ", skills_text),title
            )

            if openai_skills != "":
                # solr_search_str
                try:
                    solr_search_str = (
                        openai_skills["solr_searchstr"]
                        .replace('"fq":', "")
                        .replace("fq=", "")
                    )
                except Exception as e:
                    print("[ERROR:] [DATA PROCESSING] [solr_search_str]", e)

                # ai_skills
                try:
                    ai_skills_insert = (
                        openai_skills["skills"] + openai_skills["technologies_used"]
                    )
                    ai_skills = ", ".join(list(set(openai_skills["skills"])))
                    technologies_used = ", ".join(
                        list(set(openai_skills["technologies_used"]))
                    )
                    title = openai_skills["job_role"]
                    if type(title) == list:
                        title = title[0]
                    # role_id = check_roleid(title)
                    # skills_insert(role_id,ai_skills_insert)
                except Exception as e:
                    print("[ERROR:] [DATA PROCESSING] [ai_skills]", e)

            title.replace("/", "//")

            # Row addition only if the job contains title or description
            try:
                if len(title) == 0 or len(description) == 0:
                    pass
                else:
                    processed_df_jobs.loc[index] = (
                        [uid]
                        + [companyid]
                        + [title]
                        + [alias]
                        + [jobtype]
                        + [jobtypeid]
                        + [salaryrangefrom]
                        + [salaryrangetxt]
                        + [salaryrangetype]
                        + [description]
                        + [qualifications]
                        + [preferredskills]
                        + [preferredskillsName]
                        + [ai_skills]
                        + [technologies_used]
                        + [statename]
                        + [stateid]
                        + [shortregion]
                        + [city]
                        + [cityid]
                        + [contactname]
                        + [contactemail]
                        + [created]
                        + [workpermitname]
                        + [requiredtravel]
                        + [zipcode]
                        + [companyName]
                        + [jobid]
                        + [joblink]
                        + [jobapplylink]
                        + [jobcategory]
                        + [lng]
                        + [lat]
                        + [logo_url]
                        + [solr_search_str]
                        + [is_remote]
                        + [workpermitid]
                    )

                    print("[DATA:]")
                    print(processed_df_jobs.loc[index])

                    # text = "Data Row"
                    # print(f"{text:.^80}")
                    text = "[COMPLETED:] [DATA PROCESSING ROW]: "
                    text += f"{index+1}"
                    print(f"{text:.^72}")

            # Exception while row addition to dataframe
            except Exception as e:
                print("[ERROR:] [DATA PROCESSING] [ROW ADDITION]", e)

        # Entire Data Processing Exception
        except Exception as e:
            print("[ERROR:] [DATA PROCESSING]", e)

    # If no data raise exception; Else return data
    try:
        if processed_df_jobs.empty:
            raise NoRecordsToInsertError("[DATA PROCESSING] [NO RECORDS FOUND]")
        else:
            text = "[COMPLETED:] [DATA PROCESSING]"
            print(f"{text:.^80}")
            return processed_df_jobs

    except Exception as e:
        raise
