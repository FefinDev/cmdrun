from pycmdrun import cmd, CommandRunner

print("=== TEST 1: comando simple ===")
cmd.cd(r"C:\Users\feder\Desktop")
result = cmd.run("echo Hola desde pycmdrun")
print("stdout:", result.stdout.strip())
print("ok:", result.ok)

print("\n=== TEST 2: comando como lista ===")
result = cmd.run(["echo", "esto es una lista"])
print("stdout:", result.stdout.strip())

print("\n=== TEST 3: comando fallido ===")
result = cmd.run("exit 1")
print("ok:", result.ok)
print("returncode:", result.returncode)

print("\n=== TEST 4: verbose mode ===")
cmd2 = CommandRunner(verbose=True)
cmd2.cd(r"C:\Users\feder\Desktop")
cmd2.run("echo verbose activo")

print("\n=== TEST 5: guardar log ===")
cmd.save_log("log.txt", fmt="txt")
cmd.save_log("log.json", fmt="json")
print("log.txt y log.json guardados en el Desktop")

print("\n=== LOG COMPLETO ===")
print(cmd.log)