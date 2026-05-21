from assignments.grading import is_answer_correct, is_objective_question

from .services import AI_REVIEW_CONFIDENCE_THRESHOLD, judge_answer_with_ai


def _question_id_from_answer(answer):
    return str(answer.get('questionId') or answer.get('question_id') or '')


def _student_answer(answer):
    if not answer:
        return ''
    if answer.get('codeAnswer'):
        return answer.get('codeAnswer')
    if answer.get('code_answer'):
        return answer.get('code_answer')
    return answer.get('answer', '')


def _rule_result(question, answer):
    student_answer = _student_answer(answer)
    is_correct = is_answer_correct(student_answer, question.answer, question.type)
    return {
        'isCorrect': is_correct,
        'aiJudged': False,
        'aiConfidence': 1.0,
        'aiFeedback': '规则判断正确' if is_correct else '规则判断错误',
        'needsTeacherReview': False,
        'judgedBy': 'rule',
    }


def _review_result(message):
    return {
        'isCorrect': False,
        'aiJudged': False,
        'aiConfidence': 0.0,
        'aiFeedback': message,
        'needsTeacherReview': True,
        'judgedBy': 'ai',
        'aiFailed': True,
    }


def judge_submission_answers(assignment, answers):
    questions = list(assignment.questions.all())
    answer_map = {_question_id_from_answer(answer): dict(answer) for answer in answers or []}
    next_answers = []
    review_count = 0
    failed_count = 0

    for question in questions:
        question_id = str(question.id)
        answer = answer_map.get(question_id, {'questionId': question_id, 'answer': ''})
        answer['questionId'] = question_id

        if question.type == 'FILE_UPLOAD':
            result = _review_result('文件上传题暂不支持 AI 自动判断，请老师复核。')
        elif is_objective_question(question.type):
            result = _rule_result(question, answer)
        else:
            try:
                result = judge_answer_with_ai(question, _student_answer(answer))
            except Exception as exc:
                result = _review_result(f'AI 判断失败，请老师复核：{exc}')

        if result.get('aiConfidence') is not None and result.get('aiConfidence') < AI_REVIEW_CONFIDENCE_THRESHOLD:
            result['needsTeacherReview'] = True

        answer.update(result)
        if answer.get('needsTeacherReview'):
            review_count += 1
        if answer.get('aiFailed'):
            failed_count += 1
        next_answers.append(answer)

    return {
        'answers': next_answers,
        'reviewCount': review_count,
        'failedCount': failed_count,
    }
