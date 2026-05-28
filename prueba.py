from cmdrun import CommandRunner

cmd = CommandRunner(verbose=True)
cmd.cd(r"C:\Users\feder\OneDrive\Pictures")
cmd.run("echo Hola")
cmd.save_log("mi_log.txt")
cmd.save_log("mi_log.json", fmt="json")