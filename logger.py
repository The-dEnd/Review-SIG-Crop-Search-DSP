import ast
from datetime import datetime

def load_preferences(): #will retrieve some custom setting from a conf file, that the users may want to change (e.g. presence of some features, colors, ...)
    config = {}
    with open("resources/data/preferences.conf", "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if len(line)>0 and not line.startswith("#"): #not a comment or empty line
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip()
                config[key] = ast.literal_eval(value)
    return config

config = load_preferences()


alternativeLogFile = config["alternativeLogFile"] #if main log file has a right access issue, create a specific alternative log file
finalFile = config["finalFile"] #suffix of the files to be merged


def writeLogs(stringToLog): #will handle most of the logging
    global alternativeLogFile
    try:
        with open("logs.txt", "a") as logFile:
            logFile.write(datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")+stringToLog)
    except: #if there is an error with the normal log file
        if alternativeLogFile == "": #create the alternative log file if it doesn't exist already
            alternativeLogFile = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")+"logs.txt"
            with open(alternativeLogFile, "w") as logFile:
                logFile.write(datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")+"Error writing to main file (to be investigated); resorting to alternative logFile")
        with open(alternativeLogFile, "a") as logFile:
            logFile.write(datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")+stringToLog)
