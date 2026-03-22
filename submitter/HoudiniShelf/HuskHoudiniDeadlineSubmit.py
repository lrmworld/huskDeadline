import hou
import os
import sys
import traceback
import json
import getpass
from time import localtime

user = getpass.getuser()
lt = localtime()
year, month, day, hour, minute, sec = lt[0:6]
date = f"{str(year)[2:4]}-{str(month).zfill(2)}-{str(day).zfill(2)} - {str(hour).zfill(2)}:{str(minute).zfill(2)}:{str(sec).zfill(2)}"

def deadline_submitter_husk_task():
    renderNodes = hou.selectedNodes()
    if not renderNodes:
        return

    if renderNodes[0].type().name() not in ["usdrender_rop", "usd_rop"]:
        hou.ui.displayMessage("Select a proper USD-ROP or USDRender-ROP")
        return

    for renderNode in renderNodes:
        jobname = hou.getenv("HIPNAME")
        pool = "husk"
        secondarypool = "husk"
        comment = f"submitted by <{user}> {date}"
        department = "enoni.de"

        # Frame list
        if renderNode.evalParm(renderNode.path() + "/trange") >= 1:
            framelist = f"{int(renderNode.evalParm(renderNode.path() + '/f1'))}-{int(renderNode.evalParm(renderNode.path() + '/f2'))}"
        else:
            framelist = f"{int(hou.frame())}-{int(hou.frame())}"

        framecount = int(renderNode.evalParm(renderNode.path() + "/f2")) - int(renderNode.evalParm(renderNode.path() + "/f1")) + 1
        frame_input_count = hou.ui.readInput("Frames per task:", buttons=("OK", "Cancel"), initial_contents=str(framecount))
        if frame_input_count[0] == 1:
            return

        # Job properties dictionary
        jobProperties = {
            'usdjob': 1,
            'usdpool': pool,
            'usdsecondarypool': secondarypool,
            'usdgroup': 'none',
            'usdpriority': 50,
            'usdtasktimeout': 0,
            'usdautotimeout': 0,
            'usdconcurrent': 1,
            'usdmachinelimit': 0,
            'usdslavelimit': 1,
            'usdlimits': '',
            'usdonjobcomplete': 'Nothing',
            'usdisblacklist': 0,
            'usdmachinelist': '',
            'usdarguments': '',
            'usdlocalexport': 1,
            'usdloglevel': 2,
            'jobname': jobname,
            'comment': comment,
            'department': department,
            'pool': pool,
            'secondarypool': secondarypool,
            'group': 'none',
            'priority': 99,
            'tasktimeout': 0,
            'autotimeout': 0,
            'concurrent': 1,
            'machinelimit': 0,
            'slavelimit': 1,
            'limits': '',
            'onjobcomplete': 'Nothing',
            'overrideframes': 1,
            'framelist': framelist,
            'framespertask': int(frame_input_count[1]),
        }

        # Execute USD ROP if file doesn't exist or user overrides
        usd_file_path = renderNode.evalParm(renderNode.path() + "/lopoutput")
        if os.path.isfile(usd_file_path):
            if hou.ui.displayMessage("USD render file already exists. Override?", buttons=("Yes", "Abort")) != 0:
                return
        renderNode.parm("execute").pressButton()

        # Import Deadline functions
        try:
            from CallDeadlineCommand import CallDeadlineCommand
        except ImportError:
            hou.ui.displayMessage(
                "CallDeadlineCommand.py not found. Ensure Deadline Client is installed.", 
                title="Submit Houdini To Deadline"
            )
            return

        # Get repository path
        path = CallDeadlineCommand(["-GetRepositoryPath", "submission/Houdini/Main"]).strip().replace("\\", "/")
        if path and path not in sys.path:
            sys.path.append(path)

        try:
            import SubmitHoudiniToDeadlineFunctions as SHTDFunctions
        except Exception as e:
            hou.ui.displayMessage(f"Library import failure. Make sure Deadline is installed.\n\n{e}")
            return

        # Grab submitter info
        try:
            output = json.loads(CallDeadlineCommand([
                "-prettyJSON",
                "-GetSubmissionInfo",
                "Pools", "Groups", "MaxPriority", "TaskLimit", "UserHomeDir",
                "RepoDir:submission/Houdini/Main",
                "RepoDir:submission/Integration/Main",
                "RepoDirNoCustom:draft",
                "RepoDirNoCustom:submission/Jigsaw",
            ]))
            if output["ok"]:
                hou.putenv("Deadline_Submission_Info", json.dumps(output["result"]))
            else:
                raise Exception(output["result"])
        except Exception as e:
            hou.ui.displayMessage(f"Unable to get submitter info from Deadline:\n{e}")
            return

        # Set USD output
        jobProperties["image_out"] = hou.parm(renderNode.path() + "/spare_output_image").eval()
        jobProperties["hou_version"] = hou.getenv("_HIP_SAVEVERSION")

        # Submit to Deadline
        try:
            SHTDFunctions.SubmitRenderJob_husk(renderNode, jobProperties, "")
        except Exception as e:
            hou.ui.displayMessage(f"Can't submit to Deadline Repository.\n{e}")

# Run the submission
deadline_submitter_husk_task()