from ortools.sat.python import cp_model
import csv

# 1. CSV 파일 읽기 및 데이터 파싱
print("데이터 읽는 중...", end='')

data = []
with open("학급반편성CSP 문제 입력파일.csv",'r',encoding='utf-8') as f:
    reader = list(csv.reader(f))
    for r in reader[1:]:
        d = {"id":r[0]}
        for i in range(1,len(r)):
            d[reader[0][i]] = r[i]
        data.append(d)

ids = [d["id"] for d in data]
sexs = {d["id"]:d["sex"] for d in data}
scores = {d["id"]:int(d["score"]) for d in data}

pre_class = {d["id"]:d["24년 학급"] for d in data}
clubs = {d["id"]:d["클럽"] if d["클럽"] else None for d in data}

good_relations = {d["id"]:d["좋은관계"] if d["좋은관계"] else None for d in data}
bad_relations = {d["id"]:d["나쁜관계"] if d["나쁜관계"] else None for d in data}

leaderships = {d["id"]:d["Leadership"]=='yes' for d in data}
pianos = {d["id"]:d["Piano"]=='yes' for d in data}
not_attends = {d["id"]:d["비등교"]=='yes' for d in data}
sports = {d["id"]:d["운동선호"]=='yes' for d in data}

print("완료\n")

# 2. CSP 모델링
print("모델링 중...", end='')

model = cp_model.CpModel()
num_classes = 6
class_size = [33,33,33,33,34,34]
num_students = 200

student_vars = {}
for student in ids:
    student_vars[student] = model.NewIntVar(0, num_classes-1, f'class_{student}')

assigned_to_class = {}
for id in ids:
    assigned_to_class[id] = [model.NewBoolVar(f'assigned_{id}_to_class_{c}') for c in range(num_classes)]
    for c in range(num_classes):
        model.Add(student_vars[id] == c).OnlyEnforceIf(assigned_to_class[id][c])
        model.Add(student_vars[id] != c).OnlyEnforceIf(assigned_to_class[id][c].Not())

print("완료\n")

# 3. 제약 조건 추가
print("제약조건 추가 중...")
#   0 학급 인원수 제약
print("\t0. 학급 인원수 제약 추가")
for c in range(num_classes):
    model.Add(sum(assigned_to_class[id][c] for id in ids) == class_size[c])

#   1-A 나쁜 관계
print("\t1-A. 나쁜 관계 제약 추가")
for id in ids:
    if bad_relations[id]:
        bad_id = bad_relations[id]
        model.Add(student_vars[id] != student_vars[bad_id])

#   1-B 비등교 좋은 관계
print("\t1-B. 비등교 좋은 관계 제약 추가")
for id in ids:
    if not_attends[id] and good_relations[id]:
        good_id = good_relations[id]
        model.Add(student_vars[id] == student_vars[good_id])

#   2 리더십
print("\t2. 리더십 제약 추가")
for c in range(num_classes):
    model.Add(sum(assigned_to_class[id][c] for id in ids if leaderships[id]) >= 1)

#   3 피아노
print("\t3. 피아노 제약 추가")
num_pianos = sum(1 for id in ids if pianos[id])
min_pianos_per_class = num_pianos // num_classes
for c in range(num_classes):
    model.Add(sum(assigned_to_class[id][c] for id in ids if pianos[id]) >= min_pianos_per_class)
    model.Add(sum(assigned_to_class[id][c] for id in ids if pianos[id]) <= min_pianos_per_class + 1)

#   4 성적
print("\t4. 성적 제약 추가")
avg_score = sum(scores[id] for id in ids) / num_students
for c in range(num_classes):
    class_count = class_size[c]
    target = avg_score * class_count
    tolerance = 2  # 평균 기준이므로 오차를 더 작게 설정
    model.Add(sum(assigned_to_class[id][c] * scores[id] for id in ids) >= int(target - tolerance))
    model.Add(sum(assigned_to_class[id][c] * scores[id] for id in ids) <= int(target + tolerance))

#   5 비등교
print("\t5. 비등교 제약 추가")
num_not_attends = sum(1 for id in ids if not_attends[id])
min_not_attends_per_class = num_not_attends // num_classes
for c in range(num_classes):
    model.Add(sum(assigned_to_class[id][c] for id in ids if not_attends[id]) >= min_not_attends_per_class)
    model.Add(sum(assigned_to_class[id][c] for id in ids if not_attends[id]) <= min_not_attends_per_class + 1)

#   6 남녀 비율
print("\t6. 남녀 비율 제약 추가")
total_boy = sum(1 for id in ids if sexs[id]=='boy')
total_girl = sum(1 for id in ids if sexs[id]=='girl')
min_boy_per_class = total_boy // num_classes
min_girl_per_class = total_girl // num_classes
for c in range(num_classes):
    model.Add(sum(assigned_to_class[id][c] for id in ids if sexs[id]=='boy') >= min_boy_per_class)
    model.Add(sum(assigned_to_class[id][c] for id in ids if sexs[id]=='boy') <= min_boy_per_class + 1)
    model.Add(sum(assigned_to_class[id][c] for id in ids if sexs[id]=='girl') >= min_girl_per_class)
    model.Add(sum(assigned_to_class[id][c] for id in ids if sexs[id]=='girl') <= min_girl_per_class + 1)

#   7 운동
print("\t7. 운동 제약 추가")
num_sports = sum(1 for id in ids if sports[id])
min_sports_per_class = num_sports // num_classes
for c in range(num_classes):
    model.Add(sum(assigned_to_class[id][c] for id in ids if sports[id]) >= min_sports_per_class)
    model.Add(sum(assigned_to_class[id][c] for id in ids if sports[id]) <= min_sports_per_class + 1)

#   8 전년도 반 친구
print("\t8. 전년도 반 친구 제약 추가")
pre_class_name = []
for d in data:
    if d["24년 학급"] not in pre_class_name:
        pre_class_name.append(d["24년 학급"])
for c in range(num_classes):
    for pc in pre_class_name:
        model.Add(sum(assigned_to_class[id][c] for id in ids if pre_class[id]==pc) <= num_students//num_classes//num_classes +1)

#   9 클럽
print("\t9. 클럽 제약 추가")
club_names = []
for d in data:
    if d["클럽"] and d["클럽"] not in club_names:
        club_names.append(d["클럽"])
for cl in club_names:
    num_in_club = sum(1 for id in ids if clubs[id]==cl)
    min_in_club_per_class = num_in_club // num_classes
    for c in range(num_classes):
        model.Add(sum(assigned_to_class[id][c] for id in ids if clubs[id]==cl) >= min_in_club_per_class)
        model.Add(sum(assigned_to_class[id][c] for id in ids if clubs[id]==cl) <= min_in_club_per_class + 1)

# 4. 문제 해결
print("\n문제 해결 중...", end='')
solver = cp_model.CpSolver()
status = solver.Solve(model)

# 5. 결과 출력
if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
    print("해결 완료\n")
    class_assignments = {c: [] for c in range(num_classes)}
    for id in ids:
        assigned_class = solver.Value(student_vars[id])
        class_assignments[assigned_class].append(id)
else:
    print("해결 불가\n")
    exit(0)

# 6. 결과 검증
print("결과 검증 중...")

#   0 학급 인원수 검증
print("\t0. 학급 인원수 검증", end='\t')
print([len(class_assignments[c]) for c in range(num_classes)])

#   1-A 나쁜 관계 검증
print("\t1-A. 나쁜 관계 검증", end='\t')
conflict_count = 0
for id in ids:
    if bad_relations[id]:
        bad_id = bad_relations[id]
        if solver.Value(student_vars[id]) == solver.Value(student_vars[bad_id]):
            conflict_count += 1
print(f"나쁜 관계 위반 수: {conflict_count}")

#   1-B 비등교 좋은 관계 검증
print("\t1-B. 비등교 좋은 관계 검증", end='\t')
good_count = [0,0]
for id in ids:
    if not_attends[id] and good_relations[id]:
        good_count[1] += 1
        good_id = good_relations[id]
        if solver.Value(student_vars[id]) == solver.Value(student_vars[good_id]):
            good_count[0] += 1
print(f"좋은 관계 만족 수: {good_count[0]}/{good_count[1]}")

#   2 리더십 검증
print("\t2. 리더십 검증", end='\t')
print([sum(1 for id in class_assignments[c] if leaderships[id]) for c in range(num_classes)])

#   3 피아노 검증
print("\t3. 피아노 검증", end='\t')
print([sum(1 for id in class_assignments[c] if pianos[id]) for c in range(num_classes)])

#   4 성적 검증
print("\t4. 성적 검증", end='\t')
print([int(sum(scores[id] for id in class_assignments[c])/class_size[c]) for c in range(num_classes)])

#   5 비등교 검증
print("\t5. 비등교 검증", end='\t')
print([sum(1 for id in class_assignments[c] if not_attends[id]) for c in range(num_classes)])

#   6 남녀 비율 검증
print("\t6. 남녀 비율 검증 ( 남자의 비율 )", end='\t')
print([ int(sum(1 for id in class_assignments[c] if sexs[id]=='boy')
        /class_size[c]*100)/100
       for c in range(num_classes)])

#   7 운동 검증
print("\t7. 운동 검증", end='\t')
print([sum(1 for id in class_assignments[c] if sports[id]) for c in range(num_classes)])

#   8 전년도 반 친구 검증
print("\t8. 전년도 반 친구 검증")
for c in range(num_classes):
    pre_class_count = {}
    for id in class_assignments[c]:
        pc = pre_class[id]

        if pc not in pre_class_count:
            pre_class_count[pc] = 0
        pre_class_count[pc] += 1
    print(f"\t\tClass {c}: ", end='')
    for pc in pre_class_count:
        print(f"{pc}:{pre_class_count[pc]} ", end='')
    print()

#   9 클럽 검증
print("\t9. 클럽 검증")
for cl in club_names:
    print(f"\t\t{cl}: ", end='')
    print([sum(1 for id in class_assignments[c] if clubs[id]==cl) for c in range(num_classes)])
print("검증 완료\n")

# 7. 결과 저장
print("결과 저장 중...", end='')
with open("학급반편성CSP 문제 해답파일.csv",'w',encoding='utf-8',newline='') as f:
    writer = csv.writer(f)
    writer.writerow(["id","배정된 학급"])
    for id in ids:
        writer.writerow([id, solver.Value(student_vars[id])])
print("완료\n")
print("모든 작업 완료")