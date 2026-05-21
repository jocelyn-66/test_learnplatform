OBJECTIVE_QUESTION_TYPES = {'SINGLE_CHOICE', 'MULTIPLE_CHOICE', 'TRUE_FALSE'}


def _text(value):
    return str(value if value is not None else '').strip().lower()


def _compact(value):
    return ''.join(_text(value).split())


def _as_list(value):
    if isinstance(value, list):
        return value
    if value is None or value == '':
        return []
    return [value]


def is_objective_question(question_type):
    return question_type in OBJECTIVE_QUESTION_TYPES


def is_answer_correct(student_answer, correct_answer, question_type):
    if correct_answer is None:
        return False

    if question_type == 'MULTIPLE_CHOICE':
        student_set = {_text(item) for item in _as_list(student_answer)}
        correct_set = {_text(item) for item in _as_list(correct_answer)}
        return student_set == correct_set

    if question_type == 'FILL_BLANK':
        student = _compact(student_answer)
        correct_options = [_compact(item) for item in str(correct_answer).split('|')]
        return student in correct_options

    return _text(student_answer) == _text(correct_answer)


def legacy_answer_correctness(answer):
    value = answer.get('isCorrect')
    if isinstance(value, bool):
        return value
    if 'is_correct' in answer and isinstance(answer.get('is_correct'), bool):
        return answer.get('is_correct')
    if 'score' in answer:
        try:
            return int(answer.get('score') or 0) > 0
        except (TypeError, ValueError):
            return False
    return None


def apply_objective_correctness(assignment, answers):
    questions = {str(question.id): question for question in assignment.questions.all()}
    next_answers = []

    for answer in answers or []:
        next_answer = dict(answer)
        question = questions.get(str(next_answer.get('questionId') or next_answer.get('question_id')))
        if question and is_objective_question(question.type):
            next_answer['isCorrect'] = is_answer_correct(
                next_answer.get('answer', []),
                question.answer,
                question.type
            )
        elif question and legacy_answer_correctness(next_answer) is None:
            next_answer['isCorrect'] = None
        next_answers.append(next_answer)

    return next_answers


def merge_correctness_results(assignment, answers, results):
    answer_map = {}
    for answer in answers or []:
        question_id = str(answer.get('questionId') or answer.get('question_id'))
        if question_id:
            answer_map[question_id] = dict(answer)

    for result in results or []:
        question_id = str(result.get('questionId') or result.get('question_id'))
        if not question_id:
            continue
        answer = answer_map.get(question_id, {'questionId': question_id, 'answer': ''})
        answer['questionId'] = question_id
        answer['isCorrect'] = bool(result.get('isCorrect') if 'isCorrect' in result else result.get('is_correct'))
        answer['judgedBy'] = 'teacher'
        answer['needsTeacherReview'] = False
        for key in ['aiJudged', 'aiConfidence', 'aiFeedback']:
            snake_key = ''.join(['_' + char.lower() if char.isupper() else char for char in key]).lstrip('_')
            if key in result:
                answer[key] = result[key]
            elif snake_key in result:
                answer[key] = result[snake_key]
            elif key in answer:
                answer[key] = answer[key]
        answer_map[question_id] = answer

    ordered_answers = []
    for question in assignment.questions.all():
        question_id = str(question.id)
        if question_id in answer_map:
            ordered_answers.append(answer_map[question_id])
    return ordered_answers


def question_count(assignment):
    return assignment.questions.count()


def correct_count(assignment, answers):
    count = 0
    answer_map = {
        str(answer.get('questionId') or answer.get('question_id')): answer
        for answer in answers or []
    }

    for question in assignment.questions.all():
        correctness = legacy_answer_correctness(answer_map.get(str(question.id), {}))
        if correctness is True:
            count += 1
    return count


def review_count(assignment, answers):
    answer_map = {
        str(answer.get('questionId') or answer.get('question_id')): answer
        for answer in answers or []
    }
    count = 0
    for question in assignment.questions.all():
        answer = answer_map.get(str(question.id), {})
        if answer.get('needsTeacherReview') or answer.get('needs_teacher_review'):
            count += 1
    return count


def ai_checked_count(assignment, answers):
    answer_map = {
        str(answer.get('questionId') or answer.get('question_id')): answer
        for answer in answers or []
    }
    count = 0
    for question in assignment.questions.all():
        answer = answer_map.get(str(question.id), {})
        if answer.get('aiJudged') or answer.get('ai_judged'):
            count += 1
    return count


def ai_failed_count(assignment, answers):
    answer_map = {
        str(answer.get('questionId') or answer.get('question_id')): answer
        for answer in answers or []
    }
    count = 0
    for question in assignment.questions.all():
        answer = answer_map.get(str(question.id), {})
        if answer.get('aiFailed') or answer.get('ai_failed'):
            count += 1
    return count
