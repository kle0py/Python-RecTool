import clr, os, json, struct

print("Welcome to the Ubisoft \033[34m.rec\033[0m file \033[1mserializer\033[0m!")
print("This is a tool made by \033[4mKleopy\033[0m")
print("Code version: 1\n")

rootDir = os.path.dirname(os.path.abspath(__file__))
dllPath = os.path.join(rootDir, "bin", "RecTool.dll")

if not os.path.exists(dllPath):
    raise FileNotFoundError(f"\033[31mDLL not found at: {dllPath}\033[0m")
clr.AddReference(dllPath)

from RecTool import RecWriter, HeaderInfo, FieldDef, FieldCount, FieldDataType, FieldUse, FieldSample
from System import Enum, Single
from System.Collections.Generic import List

mode = input("Do you want to serialize a \033[34msingle file\033[0m or a \033[34mdirectory\033[0m? [1/2]\nChoice: ").strip().lower()
jsonPaths = []

if mode == "1":
    singleFile = input("\nDeserialized file (\033[34m.json\033[0m)\nInput: ").strip('"')
    if not singleFile.endswith(".json") or not os.path.isfile(singleFile):
        raise FileNotFoundError("\033[31mFile not found or invalid format.\033[0m")
    jsonPaths.append(singleFile)

elif mode == "2":
    multiplesFiles = input("\nDeserialized folder path (\033[34m.json\033[0m)\nInput: ").strip('"')
    if not os.path.isdir(multiplesFiles):
        raise NotADirectoryError("\033[31mFolder not found.\033[0m")
    jsonPaths = [os.path.join(multiplesFiles, f) for f in os.listdir(multiplesFiles) if f.endswith(".json")]

    if not jsonPaths:
        print("\033[31mNo .json files found in the folder.\033[0m")
        exit(0)
else:
    print("\033[31mInvalid choice.\033[0m Please choose '\033[1m1\033[0m' or '\033[1m2\033[0m'.")
    exit(1)

print("")

for path in jsonPaths:
    try:
        with open(path, "r", encoding="utf-8") as f:
            rawJson = json.load(f)

        headerData = rawJson["Header"]
        header = HeaderInfo()
        header.FormatName = headerData["FormatName"].ljust(8, "\x00")[:8]
        header.MapName = headerData["MapName"] if headerData["MapName"] else "\x00"
        header.VersionId = int(headerData["VersionId"])

        for fieldData in headerData["FieldDefList"]:
            fieldDef = FieldDef()
            fieldDef.Name = fieldData["Name"].ljust(8, "\x00")[:8]
            fieldDef.DataType = Enum.ToObject(FieldDataType, int(fieldData["Type"]))
            fieldDef.Use = Enum.ToObject(FieldUse, int(fieldData["Use"]))
            fieldDef.Size = int(fieldData["Size"])
            fieldDef.Count = Enum.ToObject(FieldCount, int(fieldData["Count"]))
            header.FieldDefList.Add(fieldDef)

        fileName = os.path.splitext(os.path.basename(path))[0] + ".rec"
        outputPath = os.path.join(rootDir, "output", fileName)
        os.makedirs(os.path.dirname(outputPath), exist_ok=True)

        writer = RecWriter(header, outputPath)
        fieldMap = {str(fd.Name).rstrip("\x00"): fd for fd in writer.BaseReader.Data.FieldDefList}

        for chunk in rawJson["Chunks"]:
            dateMs = int(chunk["DateMs"]) if "DateMs" in chunk else round(float(chunk["Date"]) * 1000)
            if "DateMs" in chunk and "Date" in chunk and round(float(chunk["Date"]) * 1000) != dateMs:
                dateMs = round(float(chunk["Date"]) * 1000)

            f32 = struct.unpack(">f", struct.pack(">f", dateMs / 1000.0))[0]
            if int(struct.unpack(">f", struct.pack(">f", f32 * 1000.0))[0]) < dateMs:
                bits = struct.unpack(">I", struct.pack(">f", f32))[0] + 1
                f32 = struct.unpack(">f", struct.pack(">I", bits))[0]

            chunkData = RecWriter.CreateChunkData(Single(f32))
            padSamples = sorted(chunk["PadSamples"], key=lambda p: int(p["PadId"]))

            for pad in padSamples:
                sampleList = List[FieldSample]()
                for fName, values in pad["Fields"].items():
                    fieldSample = FieldSample()
                    fieldSample.SampleFieldDef = fieldMap[fName.rstrip("\x00")]
                    for v in values:
                        fieldSample.FloatList.Add(Single(v))
                    sampleList.Add(fieldSample)
                chunkData.AddPadSample(sampleList)

            writer.AppendSample(chunkData)

        writer.SaveRec(outputPath)
        print(f"'{fileName}' \033[32mhas been successfully serialized!\033[0m")

    except Exception as e:
        print(f"\033[31mFailed to serialize\033[0m '{path}': {e}")