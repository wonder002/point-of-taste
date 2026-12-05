package com.pointoftaste.infra.persistence.member;

import org.springframework.data.jpa.repository.JpaRepository;

public interface MemberSpringDataRepository extends JpaRepository<MemberJpaEntity, Long> {}
