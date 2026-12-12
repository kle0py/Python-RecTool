import clr, os, json

print("Welcome to the Ubisoft \033[34m.rec\033[0m file \033[1mdeserializer\033[0m!")
print("This is a tool made by \033[4mKleopy\033[0m")
print("Code version: 3\n")

rootDir = os.path.dirname(os.path.abspath(__file__))
dllPath = os.path.join(rootDir, "bin", "RecTool.dll")

if not os.path.exists(dllPath):
    raise FileNotFoundError(f"\033[31mDLL not found at: {dllPath}\033[0m")
clr.AddReference(dllPath)
from RecTool import RecReader

mode = input("Do you want to deserialize a \033[34msingle file\033[0m or a \033[34mdirectory\033[0m? [1/2]\nChoice: ").strip().lower()
recPaths = []

if mode == "1":
    singleFile = input("\nRecording file (\033[34m.rec\033[0m)\nInput: ").strip('"')
    if not singleFile.endswith(".rec") or not os.path.isfile(singleFile):
        raise FileNotFoundError("\033[31mFile not found or invalid format.\033[0m")
    recPaths.append(singleFile)

elif mode == "2":
    multiplesFiles = input("\nRecording folder path (\033[34m.rec\033[0m)\nInput: ").strip('"')
    if not os.path.isdir(multiplesFiles):
        raise NotADirectoryError("\033[31mFolder not found.\033[0m")
    recPaths = [os.path.join(multiplesFiles, f) for f in os.listdir(multiplesFiles) if f.endswith(".rec")]

    if not recPaths:
        print("\033[31mNo .rec files found in the folder.\033[0m")
        exit(0)
else:
    print("\033[31mInvalid choice.\033[0m Please choose '\033[1m1\033[0m' or '\033[1m2\033[0m'.")
    exit(1)

print("")

for path in recPaths:
    try:
        reader = RecReader(path)
        data = reader.Data

        header = {
            "FormatName": str(data.FormatName).rstrip("\x00"),
            "VersionId": int(data.VersionId),
            "MapName": str(data.MapName).rstrip("\x00"),
            "HeaderSize": int(data.HeaderSize),
            "HeaderFieldNumber": int(data.HeaderFieldNumber),
            "FieldDefList": [
                {
                    "Name": str(f.Name).rstrip("\x00"),
                    "Type": int(f.DataType),
                    "Use": int(f.Use),
                    "Size": int(f.Size),
                    "Count": int(f.Count)
                } for f in data.FieldDefList
            ],
            "ReservedData": list(data.ReservedData) if data.ReservedData else []
        }

        chunks = []
        for chunk in data.ChunkList:
            DateMs = round(float(chunk.Date) * 1000)
            DateSec = round(DateMs / 1000.0, 6)

            chunks.append({
                "DateMs": DateMs,
                "Date": DateSec,
                "PadNumber": int(chunk.PadNumber),
                "PadSamples": [
                    {
                        "PadId": int(pad.PadId),
                        "Date": round(round(float(pad.Date) * 1000) / 1000.0, 6),
                        "Fields": {
                            str(s.SampleFieldDef.Name).rstrip("\x00"): [float(v) for v in s.FloatList]
                            for s in pad.SampleFieldList
                        }
                    } for pad in chunk.PadSampleList
                ],
                "InputDescList": [
                    {
                        "padId": int(desc.padId),
                        "firstVectorIndex": int(desc.firstVectorIndex),
                        "numVectors": int(desc.numVectors),
                        "padding": int(desc.padding)
                    } for desc in chunk.InputDescList
                ]
            })

        foundPadNumber = int(data.FoundPadNumber)

        fileName = os.path.splitext(os.path.basename(path))[0] + ".json"
        outputPath = os.path.join(rootDir, "output", fileName)
        os.makedirs(os.path.dirname(outputPath), exist_ok=True)

        with open(outputPath, "w", encoding="utf-8") as f:
            json.dump({"Header": header, "Chunks": chunks, "FoundPadNumber": foundPadNumber}, f, indent=2)

        print(f"'{fileName}' \033[32mhas been successfully deserialized!\033[0m")

    except Exception as e:
        print(f"\033[31mFailed to deserialize\033[0m '{path}': {e}")