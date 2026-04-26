SELECT paper1.title AS paper_title,
       paper2.title AS co_author_paper_title
FROM arxiv_papers AS paper1
JOIN arxiv_papers AS paper2
    ON paper1.id != paper2.id
WHERE paper2.authors LIKE CONCAT('%', paper1.submitter, '%')
ORDER BY paper_title ASC, co_author_paper_title ASC;